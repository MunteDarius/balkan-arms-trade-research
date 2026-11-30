import comtradeapicall as ct
import pandas as pd
import time

codes = ["930621", "930629", "930630", "930690"]
# (exporter code, importer code, label)
pairs = [(70, 757, "BiH->Switzerland"), (70, 792, "BiH->Turkiye"),
         (70, 458, "BiH->Malaysia"), (70, 688, "BiH->Serbia"),
         (688, 70, "Serbia->BiH"), (688, 842, "Serbia->USA")]

def get(rep, par, flow, code):
    try:
        d = ct.previewFinalData(
            typeCode='C', freqCode='A', clCode='HS', period='2022',
            reporterCode=str(rep), cmdCode=code, flowCode=flow,
            partnerCode=str(par), partner2Code=None, customsCode=None,
            motCode=None, maxRecords=500, format_output='JSON',
            aggregateBy=None, breakdownMode='classic',
            countOnly=None, includeDesc=True)
    except Exception as e:
        print("  error:", e)
        return None, None
    if d is None or len(d) == 0:
        return None, None
    wt = d['netWgt'].sum() if 'netWgt' in d.columns else None
    return d['primaryValue'].sum(), wt

rows = []
for exp, imp, label in pairs:
    for c in codes:
        print(label, c)
        xv, xw = get(exp, imp, 'X', c); time.sleep(2)
        mv, mw = get(imp, exp, 'M', c); time.sleep(2)
        rows.append({"pair": label, "hs6": c, "exp_value": xv, "imp_value": mv,
                     "exp_kg": xw, "imp_kg": mw})

df = pd.DataFrame(rows)
df.to_csv("data/hs6_drilldown_2022.csv", index=False)
pd.set_option("display.width", 200)
print(df.dropna(subset=["exp_value", "imp_value"], how="all").to_string(index=False))
