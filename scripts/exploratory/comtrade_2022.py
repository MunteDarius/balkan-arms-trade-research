import comtradeapicall as ct
import pandas as pd

# Comtrade reporter codes; verify against Comtrade's reference table if results look wrong
reporters = {"Serbia": "688", "Bosnia": "70", "Bulgaria": "100",
             "Romania": "642", "Ukraine": "804", "Moldova": "498"}

frames = []
for name, code in reporters.items():
    print("Fetching", name)
    df = ct.previewFinalData(
        typeCode='C', freqCode='A', clCode='HS', period='2022',
        reporterCode=code, cmdCode='9306',
        flowCode='X', partnerCode=None, partner2Code=None,
        customsCode=None, motCode=None, maxRecords=500,
        format_output='JSON', aggregateBy=None, breakdownMode='classic',
        countOnly=None, includeDesc=True)
    if df is not None and len(df):
        frames.append(df)
    else:
        print("  no data returned for", name)

if frames:
    out = pd.concat(frames)
    out.to_csv("data/comtrade_9306_2022.csv", index=False)
    cols = ['reporterDesc', 'partnerDesc', 'primaryValue']
    print(out[cols].sort_values('primaryValue', ascending=False).head(15))
else:
    print("Nothing returned at all")
