import os, sys, requests  # pip install requests

r = requests.post(
    "https://xtraocr.com/v1/parse",
    headers={"Authorization": "Bearer " + os.environ["XTRA_KEY"]},
    files={"file": open(sys.argv[1], "rb")},
    data={"outputs": "markdown"},
    timeout=130,
)
r.raise_for_status()
print(r.json()["markdown"])
