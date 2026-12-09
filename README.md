# Open Requests Exporter

A Python CLI that reads paginated responses from a local mock GET API and exports unique open requests to `open_requests.csv`.

## Requirements

- Python 3.9 or newer, available as `python3`.
- Write permission in the working directory.
- Only the Python standard library is used; no packages or network access are required.

## Project Structure

```text
.
├── main.py             # Mock API, processing, CSV export, and CLI
├── test_main.py        # Automated CLI tests
├── README.md
├── .gitignore
└── open_requests.csv   # Generated output, ignored by Git
```

## Run the Application

From the project directory:

```sh
python3 main.py
```

The application writes `open_requests.csv` in the current working directory and exits with code `0`. A successful export replaces any existing output file.

Expected CSV content:

```csv
id,title
R1,Check meter
R3,"Review pump, then log"
```

The file uses UTF-8 encoding and CRLF record endings.

## Simulate an HTTP Failure

```sh
python3 main.py --fail-page-2
```

The application reports the following to stderr and exits with code `1`:

```text
Error: GET /requests?page=2 returned HTTP 503
```

Any existing CSV remains byte-for-byte unchanged. If no output file exists, none is created.

## Automated Tests

```sh
python3 -B -m unittest -v
```

The three tests execute the actual CLI in temporary directories. They verify the complete successful CSV, preservation of an existing CSV on HTTP 503, and absence of a new CSV on failure. Project output files are unaffected.

## Implementation Decisions

- **Pagination:** Start at `/requests` and follow each returned `next` path until it is `None` (JSON `null`). Repeated paths are rejected to prevent infinite loops.
- **Filtering and deduplication:** Match status exactly against `"open"` before adding an ID to a set. A list preserves first-open encounter order and the first open title. Closed occurrences do not block later open records. Open records require string IDs and titles.
- **CSV escaping:** Use `csv.writer` with UTF-8 and `newline=""` so commas, quotes, and embedded newlines are escaped correctly.
- **Error handling:** Check every HTTP status before processing a page. Complete all retrieval before writing a temporary file, then use `os.replace` to replace the output. HTTP, validation, and file errors are reported to stderr with exit code `1`.

## AI Assistance
I used OpenAI Codex in VS Code to assist with implementing planning, code generation, code review and automated testing. One prompt I used was: "Complete all API retrieval succesfully before opening the output CSV for writing." I verified this implementation decision by simulating an HTTP 503 response on the second page. I also independently executed the automated test suite the validae the expected output, error reporting, and file preservation behavior.