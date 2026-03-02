from __future__ import annotations
import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from rich.console import Console

# NOTE:
# GPT Researcher internal import paths can vary by version.
# This import matches GPT Researcher docs/examples that use DetailedReport.
from backend.report_type import DetailedReport  # type: ignore

from .storage import RunStore
from .wordcount import count_words
from .export_docx import md_to_docx_simple

console = Console()

def load_prompt(path: Path) -> str:
    return path.read_text(encoding="utf-8")

@dataclass
class SuperReportConfig:
    target_words: int
    language: str
    tone: str
    outline: dict
    section_words: dict
    quality: dict
    export: dict
    run: dict

    @staticmethod
    def from_yaml(path: Path) -> "SuperReportConfig":
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return SuperReportConfig(**data)

class SuperReport:
    def __init__(self, cfg: SuperReportConfig, run_id: str) -> None:
        self.cfg = cfg
        self.run_id = run_id
        self.store = RunStore(Path("runs") / run_id)

        self.p_system = load_prompt(Path("prompts/00_system_quality.md"))
        self.p_outline = load_prompt(Path("prompts/10_outline.md"))
        self.p_section = load_prompt(Path("prompts/20_section_writer.md"))
        self.p_critic = load_prompt(Path("prompts/30_section_critic.md"))
        self.p_editor = load_prompt(Path("prompts/40_global_editor.md"))
        self.p_factcheck = load_prompt(Path("prompts/50_factcheck.md"))

    async def _run_detailed_report(self, query: str, report_source: str, config_path: str) -> str:
        dr = DetailedReport(
            query=query,
            report_type="research_report",
            report_source=report_source,
            source_urls=[],
            config_path=config_path,
            tone=None,
            websocket=None,
            subtopics=[],
            headers={}
        )
        return await dr.run()

    async def generate(self, topic: str, report_source: str = "web_search", config_path: str = "config/superreport.yaml") -> Path:
        load_dotenv()
        console.print(f"[bold]Run:[/bold] {self.run_id}")

        # 1) Outline (resumable)
        outline = self.store.read_json("outline.json")
        if outline is None:
            outline_prompt = (
                self.p_system + "\n\n" +
                self.p_outline.format(
                    target_words=self.cfg.target_words,
                    min_sections=self.cfg.outline["min_sections"],
                    max_sections=self.cfg.outline["max_sections"],
                    min_subsections=self.cfg.outline["min_subsections"],
                    max_subsections=self.cfg.outline["max_subsections"],
                ) + "\n\nTopic:\n" + topic
            )

            console.print("[cyan]Generating outline...[/cyan]")
            outline_text = await self._run_detailed_report(outline_prompt, report_source, config_path)

            # Expect JSON only; store raw if parse fails
            try:
                cleaned = outline_text.strip()
                if "```" in cleaned:
                    cleaned = cleaned.split("```")[-1].strip()
                outline = json.loads(cleaned)
            except Exception:
                self.store.write_text("outline_raw.txt", outline_text)
                raise RuntimeError("Outline did not return valid JSON. See runs/<id>/outline_raw.txt")

            self.store.write_json("outline.json", outline)

        sections: list[dict[str, Any]] = outline["sections"]

        # 2) Section generation (resumable)
        compiled_sections: list[str] = []
        for i, sec in enumerate(sections, start=1):
            h1 = sec["h1"]
            target_words = int(sec.get("target_words", 1500))
            sec_name = f"section_{i:02d}.md"
            existing = self.store.read_text(sec_name)
            if existing:
                compiled_sections.append(existing)
                continue

            attempts = 0
            while True:
                attempts += 1
                if attempts > self.cfg.run.get("max_attempts_per_section", 3):
                    raise RuntimeError(f"Failed after retries: {h1}")

                prompt = (
                    self.p_system + "\n\n" +
                    self.p_section.format(
                        h1=h1,
                        target_words=target_words,
                        min_cites=self.cfg.quality.get("min_citations_per_section", 4),
                    )
                    + "\n\nSubsections:\n" + json.dumps(sec.get("subsections", []), ensure_ascii=False, indent=2)
                    + "\n\nTopic context:\n" + topic
                )

                console.print(f"[cyan]Writing {i}/{len(sections)}:[/cyan] {h1} (attempt {attempts})")
                md = await self._run_detailed_report(prompt, report_source, config_path)

                # Quick quality checks
                wc = count_words(md)
                if wc < int(target_words * 0.85) or wc > int(target_words * 1.20):
                    console.print(f"[yellow]Word count off ({wc}). Retrying...[/yellow]")
                    continue
                if self.cfg.quality.get("require_citations_per_section", True) and md.count("[^") < self.cfg.quality.get("min_citations_per_section", 4):
                    console.print("[yellow]Too few citations. Retrying...[/yellow]")
                    continue

                # Critic pass (best-effort JSON)
                critic_prompt = self.p_system + "\n\n" + self.p_critic + "\n\nSECTION:\n" + md
                critic_raw = await self._run_detailed_report(critic_prompt, report_source, config_path)

                try:
                    cleaned = critic_raw.strip()
                    if "```" in cleaned:
                        cleaned = cleaned.split("```")[-1].strip()
                    critic_json = json.loads(cleaned)
                except Exception:
                    critic_json = {"rewrite_required": False, "issues": [{"type":"structure","severity":"low","note":"Critic JSON parse failed","fix":"Manual review"}]}

                if critic_json.get("rewrite_required", False):
                    fixes = json.dumps(critic_json.get("issues", []), ensure_ascii=False, indent=2)
                    rewrite_prompt = (
                        self.p_system
                        + "\n\nRewrite the section applying these fixes:\n"
                        + fixes
                        + "\n\nOriginal section:\n"
                        + md
                    )
                    console.print("[cyan]Rewriting section with critic fixes...[/cyan]")
                    md = await self._run_detailed_report(rewrite_prompt, report_source, config_path)

                self.store.write_text(sec_name, md)
                compiled_sections.append(md)
                break

        # 3) Compile draft
        report = "# " + outline.get("title", "Research Report") + "\n\n" + "\n\n".join(compiled_sections)
        self.store.write_text("compiled_draft.md", report)

        # 4) Global edit pass
        editor_prompt = self.p_system + "\n\n" + self.p_editor.format(target_words=self.cfg.target_words) + "\n\nDRAFT:\n" + report
        console.print("[cyan]Global edit pass...[/cyan]")
        edited = await self._run_detailed_report(editor_prompt, report_source, config_path)
        self.store.write_text("report_edited.md", edited)

        # 5) Factcheck checklist
        fact_prompt = self.p_system + "\n\n" + self.p_factcheck + "\n\nREPORT:\n" + edited
        console.print("[cyan]Factcheck pass...[/cyan]")
        checklist = await self._run_detailed_report(fact_prompt, report_source, config_path)
        self.store.write_text("factcheck_checklist.md", checklist)

        # 6) Export
        out_dir = Path("output")
        out_dir.mkdir(exist_ok=True)
        out_md = out_dir / f"{self.run_id}.md"
        out_md.write_text(edited, encoding="utf-8")

        if self.cfg.export.get("docx", True):
            out_docx = out_dir / f"{self.run_id}.docx"
            md_to_docx_simple(edited, out_docx)

        console.print(f"[green]Done.[/green] Output: {out_md}")
        return out_md
