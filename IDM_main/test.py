import requests
import multiprocessing as mp

URL = "http://localhost:8000/download"
OUTPUT_FILE = "output.zip"
CHUNK_SIZE = 1024 * 5  # 5 KB


def download_chunk(args):
    index, start, end = args
    headers = {"Range": f"bytes={start}-{end}"}

    print(f"Process {index} downloading {start}-{end}")
    res = requests.get(URL, headers=headers)

    return (index, res.content)


if __name__ == "__main__":
    # Step 1: Get file size
    res = requests.head(URL)
    file_size = int(res.headers.get("Content-Length", 0))

    print("File size:", file_size)

    # Step 2: Create ranges
    ranges = []
    start = 0
    index = 0

    while start < file_size:
        end = min(start + CHUNK_SIZE - 1, file_size - 1)
        ranges.append((index, start, end))
        start = end + 1
        index += 1

    print("Total chunks:", len(ranges))

    # Step 3: Parallel download
    with mp.Pool(processes=4) as pool:
        results = pool.map(download_chunk, ranges)

    # Step 4: Sort chunks
    results.sort(key=lambda x: x[0])

    # Step 5: Merge
    with open(OUTPUT_FILE, "wb") as f:
        for _, data in results:
            f.write(data)

    print("Download complete!")