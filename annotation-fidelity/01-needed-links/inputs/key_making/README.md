# How the answer key was made

Most of these files are held back until the run is over, because agents under test could find them. Only this page and `KEY_RULES.md` are public before.

| File | What it is |
|---|---|
| `KEY_RULES.md` | The rules the readers worked by |
| `find_refs.py`, `refs.json` | The list of written references, and the script behind it. The script is kept as a record: it also needs the source files and an earlier list |
| `verdicts_reader_1.json`, `verdicts_reader_2.json` | The verdicts of the two readers |
| `settled_by_third_reader.json` | The verdicts of the third reader where the two differed, and for two entries that the third reader added |
| `build_key.py` | Joins these files to `../answer_key.json` and prints how often the readers agreed |

The readers were `claude-opus-5-6` agents that had seen no graph of these rules.
