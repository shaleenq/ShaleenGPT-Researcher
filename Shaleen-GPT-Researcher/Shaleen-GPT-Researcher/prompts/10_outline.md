Create an outline designed to produce ~{target_words} words total.

Must include sections:
1) Executive Summary
2) Introduction & Problem Statement
3) Methodology (how sources were selected, limitations)
4) 7–11 topical sections (each with subsections)
5) Risks / Limitations / Counterarguments
6) Conclusion
7) References

Constraints:
- {min_sections}–{max_sections} main sections total
- Each topical section: {min_subsections}–{max_subsections} subsections
- For each topical section include a subsection named “Evidence & Sources”

Return JSON only:
{
 "title": "...",
 "sections": [
   {
     "h1":"...",
     "target_words": 1500,
     "subsections":[
       {"h2":"...","target_words":400},
       ...
     ]
   }
 ]
}
