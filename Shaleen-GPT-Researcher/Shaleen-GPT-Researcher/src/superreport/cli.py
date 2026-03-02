import argparse
import asyncio
from datetime import datetime
from pathlib import Path

from .pipeline import SuperReport, SuperReportConfig

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True, help="Research topic/question")
    parser.add_argument("--run-id", default=None, help="Run id (default: timestamp)")
    parser.add_argument("--source", default="web_search", help="web_search or local")
    parser.add_argument("--config", default="config/superreport.yaml", help="Path to config")
    args = parser.parse_args()

    run_id = args.run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
    cfg = SuperReportConfig.from_yaml(Path(args.config))

    sr = SuperReport(cfg, run_id=run_id)
    asyncio.run(sr.generate(topic=args.topic, report_source=args.source, config_path=args.config))
