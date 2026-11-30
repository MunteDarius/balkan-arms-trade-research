import comtradeapicall as ct
import pandas as pd
import time

exp = pd.read_csv("data/comtrade_9306_2022.csv")
exp = exp[(exp.partnerDesc != "World") & (exp.reporterCode.astype(int).isin([688, 70]))]
# top 15 partners per exporter
exp = exp.sort_values("primaryValue", ascending=False).groupby("reporterCode").head(15)

rows = []
for _, r in exp.iterrows():
    rep, par = int(r.reporterCode), int(r.partnerCode)
    print(f"Mirror: {r.partnerDesc} importing from {r.reporterDesc}")
    try:
        m = ct.previewFinalData(
            typeCode='C', freqCode='A', clCode='HS', period='2022',
            reporterCode=str(par), cmdCode='9306', flowCode='M',
            partnerCode=str(rep), partner2Code=None, customsCode=None,
            motCode=None, maxRecords=500, format_output='JSON',
            aggregateBy=None, breakdownMode='classic',
            countOnly=None, includeDesc=True)
        mirror_val = m['primaryValue'].sum() if m is not None and len(m) else None
    except Exception as e:
        print("  error:", e)
        mirror_val = None
    rows.append({"exporter": r.reporterDesc, "partner": r.partnerDesc,
                 "exporter_reported": r.primaryValue, "partner_reported": mirror_val})
    time.sleep(2)

df = pd.DataFrame(rows)
df["ratio"] = df["partner_reported"] / df["exporter_reported"]
df.to_csv("data/mirror_9306_2022.csv", index=False)
pd.set_option("display.width", 200)
print(df.sort_values("exporter_reported", ascending=False).to_string(index=False))
