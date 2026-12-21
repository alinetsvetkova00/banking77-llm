from pathlib import Path
from urllib.request import urlretrieve

data_dir = Path(__file__).resolve().parent / "data"
data_dir.mkdir(exist_ok=True)

base_url = "https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data"

for filename in ["train.csv", "test.csv"]:
    urlretrieve(f"{base_url}/{filename}", data_dir / filename)
    print(f"Скачан файл: {filename}")

print("Датасет успешно загружен!")

python3 -m pip install pandas matplotlib ipykernel