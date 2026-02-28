import os
import requests
from argparse import ArgumentParser
from multiprocessing import Pool
from pathlib import Path

from tqdm import tqdm

index_files = [
    "all_6xx_Jun_29.json",
    # "all_7xx_Apr_6.json",
    # "all_8xx_Jun_29.json",
    # "all_9xx_Jun_29.json",
    # "all_10xx_Jun_29.json",
]

BASE_URL = "https://openaipublic.blob.core.windows.net/minecraft-rl"
DATA_DIR = "data/minerl/videos"
os.makedirs(DATA_DIR, exist_ok=True)


def download_single_video(relpath: str):
    filename = "_".join(Path(relpath).parts[-2:])
    filepath = os.path.join(f"{DATA_DIR}", os.path.basename(filename))
    if os.path.exists(filepath):
        print(f"{filepath} exist")
        return True

    temp_path = filepath.replace("mp4", "tmp")
    try:
        response = requests.get(os.path.join(BASE_URL, relpath), stream=True, timeout=30)
        response.raise_for_status()
        with open(temp_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
        os.rename(temp_path, filepath)
        print(f"Successfully downloaded {filepath}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Request failed for {filepath}: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error downloading {filepath}: {e}")
        return False
    finally:
        # clean up on failure
        if os.path.exists(temp_path):
            os.remove(temp_path)


if __name__ == "__main__":
    parser = ArgumentParser(description="Download OpenAI MineRL dataset")
    parser.add_argument("--num-workers", type=int, default=4)
    args = parser.parse_args()

    data = []
    for index in index_files:
        data.extend(requests.get(os.path.join(f"{BASE_URL}/snapshots", index)).json()["relpaths"])
    with Pool(processes=args.num_workers) as pool:
        results = list(tqdm(pool.imap_unordered(download_single_video, data), total=len(data), desc="Downloading videos"))

    successful = sum(1 for success in results if success)
    print(f"Done! Downloaded: {successful}/{len(data)} videos to {DATA_DIR}")
