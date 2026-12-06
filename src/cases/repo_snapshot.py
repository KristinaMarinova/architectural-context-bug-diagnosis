from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve
from zipfile import ZipFile

from src.run_paths import PROJECT_ROOT


REPOS = PROJECT_ROOT / "repos"


def get_snapshot(repo, commit):
    folder = REPOS / f"{Path(repo).name}-{commit}"

    if folder.is_dir():
        return folder

    REPOS.mkdir(exist_ok=True)

    with TemporaryDirectory(dir=REPOS) as temp:
        zip_path = Path(temp) / "source.zip"

        # download the source code for this exact commit
        urlretrieve(f"https://codeload.github.com/{repo}/zip/{commit}", zip_path)

        with ZipFile(zip_path) as archive:  # open the downloaded ZIP
            archive.extractall(temp)  # unpack it into the temp folder

        # move the extracted folder to its final location only after unpacking succeeds
        (Path(temp) / folder.name).rename(folder)

    return folder
