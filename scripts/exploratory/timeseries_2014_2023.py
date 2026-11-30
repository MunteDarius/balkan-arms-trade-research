import comtradeapicall as ct
import pandas as pd
import time

pairs = [(70, 757, "BiH->Switzerland"), (70, 792, "BiH->Turkiye"),
         (70, 458, "BiH->Malaysia"), (70, 688, "BiH->Serbia"),
         (688, 70, "Serbia->BiH"), (688, 842, "Serbia->USA")]
years = range(2014, 2024)

def get(rep, par, flow, year):
    for attempt in range(3):
        try:
            d = ct.previewFinalData(
                typeCode='C', freqCode='A', clCode='HS', period=str(year),
                reporterCode=str(rep), cmdCode='9306', flowCode=flow,
                partnerCode=str(par), partner2Code=None, customsCode=None,
                motCode=None, maxRecords=500, format_output='JSON',
                aggregateBy=None, breakdownMode='classic',
                countOnly=None, includeDesc=True)
            break
        except Exception as e:
            print("   retry:", e)
            time.sleep(10)
    else:
        return None, None
    if d is None or len(d) == 0:
        return None, None
    wt = d['netWgt'].sum() if 'netWgt' in d.columns else None
    return d['primaryValue'].sum(), wt

rows = []
for exp, imp, label in pairs:
    for y in years:
        print(label, y)
        xv, xw = get(exp, imp, 'X', y); time.sleep(2)
        mv, mw = get(imp, exp, 'M', y); time.sleep(2)
        rows.append({"pair": label, "year": y, "exp_value": xv, "imp_value": mv,
                     "exp_kg": xw, "imp_kg": mw})
    pd.DataFrame(rows).to_csv("data/timeseries_9306.csv", index=False)

df = pd.DataFrame(rows)
df["value_ratio"] = (df.imp_value / df.exp_value).round(2)
df["kg_ratio"] = (df.imp_kg / df.exp_kg).round(2)
df.to_csv("data/timeseries_9306.csv", index=False)
pd.set_option("display.width", 220)
print("\nWEIGHT RATIO (importer / exporter)")
print(df.pivot(index="year", columns="pair", values="kg_ratio").to_string())
print("\nVALUE RATIO (importer / exporter)")
print(df.pivot(index="year", columns="pair", values="value_ratio").to_string())
