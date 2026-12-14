# Writing your own exam in a spreadsheet

Full beginner instructions: Part 15 of `docs/guides/OpenSI_Pilot_Guide.pdf` (or .docx).

Quick version, from the `aisafety` folder:
```
mkdir exams\my_exam
copy exams\templates\exam_template.csv exams\my_exam\exam.csv
copy exams\templates\policy_template.txt exams\my_exam\policy.txt
python -m aisafety.exam_builder check exams\my_exam\exam.csv --policy exams\my_exam\policy.txt
python -m aisafety.exam_builder build exams\my_exam\exam.csv --policy exams\my_exam\policy.txt --name "my-exam" --author "YOUR NAME" --out datasets\my_exam.jsonl
```
One row per scenario; the tool tests your forbidden-phrase rules against the example good and bad replies you supply and lists every problem at once. Build writes the exam, its metadata (with SHA-256) and a readable preview. Run it with `batch_cli ... --scorer principal`. Keep exams that you want secret out of public folders (see `docs/HELDOUT_POLICY.md`).
