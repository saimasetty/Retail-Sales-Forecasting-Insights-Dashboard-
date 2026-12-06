from pathlib import Path
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'data/raw/online_retail.zip'
out.parent.mkdir(parents=True,exist_ok=True)
url='https://archive.ics.uci.edu/static/public/352/online+retail.zip'
print('Downloading official UCI Online Retail dataset...')
urllib.request.urlretrieve(url,out)
print('Saved:',out)
