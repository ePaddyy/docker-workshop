from pathlib import Path

cur_dir = Path.cwd()

curr_file = Path(__file__).name

print(f"Current directory: {cur_dir}")

for filepath in cur_dir.iterdir():
    if filepath.name == curr_file:
        continue

    print(f"      - {filepath.name}")

    if filepath.is_file():
        content = filepath.read_text(encoding='utf-8')
        print(f"     Content: {content}")
    elif filepath.is_dir():
        print("      - (Directory)")