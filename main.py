"""Export open requests from a paginated mock API."""

import argparse
import csv
import os
import sys
import tempfile
from functools import partial
from pathlib import Path


MOCK_RESPONSES = {
    "/requests": {
        "items": [
            {"id": "R1", "title": "Check meter", "status": "open"},
            {"id": "R2", "title": "Close ticket", "status": "closed"},
        ],
        "next": "/requests?page=2",
    },
    "/requests?page=2": {
        "items": [
            {"id": "R1", "title": "Updated title", "status": "open"},
            {"id": "R3", "title": "Review pump, then log", "status": "open"},
        ],
        "next": None,
    },
}


class APIError(Exception):
    """A mock API request returned a non-200 HTTP status."""


def mock_get(path: str, fail_page_2: bool = False) -> tuple[int, dict]:
    """Return an HTTP status and a decoded JSON response for a local path."""
    if fail_page_2 and path == "/requests?page=2":
        return 503, {"error": "Service unavailable"}
    if path not in MOCK_RESPONSES:
        return 404, {"error": "Not found"}
    return 200, MOCK_RESPONSES[path]


def collect_open_requests(get) -> list[dict[str, str]]:
    """Retrieve every page and retain the first open occurrence of each ID."""
    path = "/requests"
    visited_paths = set()
    seen_ids = set()
    open_requests = []

    while path is not None:
        if path in visited_paths:
            raise ValueError(f"Pagination repeated path {path}")
        visited_paths.add(path)

        status_code, response = get(path)
        if status_code != 200:
            raise APIError(f"GET {path} returned HTTP {status_code}")

        if (
            not isinstance(response, dict)
            or not isinstance(response.get("items"), list)
            or "next" not in response
        ):
            raise ValueError(f"Invalid response at {path}: expected items and next")

        next_path = response["next"]
        if next_path is not None and (
            not isinstance(next_path, str) or not next_path
        ):
            raise ValueError(f"Invalid next path at {path}")

        for item in response["items"]:
            if not isinstance(item, dict):
                raise ValueError(f"Invalid request record at {path}")
            if item.get("status") != "open":
                continue

            request_id = item.get("id")
            title = item.get("title")
            if not isinstance(request_id, str) or not isinstance(title, str):
                raise ValueError(f"Open request at {path} must have a string id and title")
            if request_id in seen_ids:
                continue

            seen_ids.add(request_id)
            open_requests.append({"id": request_id, "title": title})

        path = next_path

    return open_requests


def write_csv(records: list[dict[str, str]], output_path: Path) -> None:
    """Write a complete CSV, then atomically replace the destination."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=output_path.parent,
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as csv_file:
            temporary_path = Path(csv_file.name)
            writer = csv.writer(csv_file)
            writer.writerow(["id", "title"])
            writer.writerows((record["id"], record["title"]) for record in records)

        os.replace(temporary_path, output_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fail-page-2",
        action="store_true",
        help="simulate an HTTP 503 response on the second page",
    )
    args = parser.parse_args()
    output_path = Path("open_requests.csv")

    try:
        get = partial(mock_get, fail_page_2=args.fail_page_2)
        records = collect_open_requests(get)
        write_csv(records, output_path)
    except (APIError, ValueError, OSError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Wrote {len(records)} open requests to {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
