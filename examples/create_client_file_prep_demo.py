"""Create synthetic Client File Prep examples without changing existing files."""

import argparse
import functools
import http.server
import math
import struct
import threading
import wave
import zlib
from pathlib import Path

import pandas as pd

from app.file_tools.client_files import build_download_plan, build_local_plan, execute_plan, load_dataset


def write_png(path, color):
    width, height = 96, 64
    pixels = b"".join(b"\x00" + bytes(color) * width for _ in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


def write_audio(path):
    rate = 16000
    samples = (int(8000 * math.sin(2 * math.pi * 440 * i / rate)) for i in range(rate // 2))
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        audio.writeframes(b"".join(struct.pack("<h", sample) for sample in samples))


class QuietFileHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "client_file_prep_demo")
    args = parser.parse_args()
    root = args.output.resolve()
    if root.exists():
        raise SystemExit(f"Demo folder already exists. Choose another --output path: {root}")
    root.mkdir(parents=True)
    source = root / "original_files"
    source.mkdir()
    write_png(source / "123456789.png", (52, 110, 190))
    write_audio(source / "987654321.wav")
    (source / "555000111.txt").write_text("Synthetic project note.\n", encoding="utf-8")
    write_png(source / "222333444.png", (35, 155, 105))

    rows = pd.DataFrame([
        ["123456789", "125678", "Samsung", "A51", "Picture"],
        ["987654321", "125679", "Nokia", "G42", "Audio"],
        ["555000111", "125680", "Google", "Pixel 7", "Note"],
        ["222333444", "125681", "Apple", "iPhone 14", "Picture"],
    ], columns=["Original ID", "Client ID", "Brand", "Model", "Media Type"])
    rows.insert(0, "Project", "DEMO01")
    workbook = root / "sample_dataset.xlsx"
    rows.to_excel(workbook, sheet_name="Data", index=False)
    rows.to_csv(root / "sample_dataset.csv", index=False, encoding="utf-8-sig")
    data = load_dataset(workbook, "Data")

    patterns = {
        "prepared_project_a": "{Client ID}_{Brand}_{Model}",
        "prepared_project_b": "{Project} - {Client ID} - {Media Type}",
    }
    for folder, pattern in patterns.items():
        plan = build_local_plan(data, source, "Original ID", pattern, root / folder)
        results, _ = execute_plan(plan, root / folder, "local")
        if any(result["status"] != "Copied" for result in results):
            raise RuntimeError(f"Could not prepare all files for {folder}: {results}")

    handler = functools.partial(QuietFileHandler, directory=str(source))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            download_data = data.copy()
            filenames = {file.stem: file.name for file in source.iterdir() if file.is_file()}
            download_data["Link"] = download_data["Original ID"].map(
                lambda value: f"http://127.0.0.1:{port}/{filenames[value]}"
            )
            plan = build_download_plan(download_data, "Link", patterns["prepared_project_a"], root / "prepared_from_links")
            results, _ = execute_plan(plan, root / "prepared_from_links", "download")
            if any(result["status"] != "Downloaded" for result in results):
                raise RuntimeError(f"Could not download all demo files: {results}")
        finally:
            server.shutdown()
            thread.join()

    (root / "README.md").write_text(
        "# Client File Prep demo\n\n"
        "All data and files are synthetic. Open Client File Prep and select `sample_dataset.xlsx`, worksheet `Data`.\n\n"
        "Choose `Files from folder`, select `original_files`, and match `Original ID`.\n\n"
        "Project A uses `{Client ID}_{Brand}_{Model}`. Project B uses `{Project} - {Client ID} - {Media Type}`.\n\n"
        "The prepared folders contain copies and CSV reports. `prepared_from_links` was downloaded from a temporary local server during demo creation. The server has stopped, so those links are not reusable.\n",
        encoding="utf-8",
    )
    print(f"Demo created at {root}")
    print("Prepared four files for each project and downloaded four files from the temporary local server.")


if __name__ == "__main__":
    main()
