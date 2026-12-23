# Loan Default Risk Analysis in Power BI Desktop

Yeh public SBA 7(a) data par personal portfolio project hai. FY2010–19 approvals ka snapshot 30 September 2026 tak ka hai.

## Report kaise dekhein

1. [LoanRisk Redesigned.pbix](LoanRisk%20Redesigned.pbix) download karke Power BI Desktop mein kholo. Portfolio Overview dikhega.
2. Approval FY slicer mein ek year select karo. Cards aur table us saal ke resolved approvals dikhayenge. Wahi year dobara click karke filter clear karo.
3. Neeche Risk Drivers tab select karo. Variable term bar par click karo aur loan size table dekho. Bar dobara click karke selection hatao.
4. Approval Decision tab mein Test FY se 2019 choose karo. Table total 32,438, Review loans 2,506, Defaults captured 68 aur Repaid rejected 406 dikhne chahiye. Filter clear karne par 75,298 test loans hain.

## Data model

Left sidebar mein Model view choose karo. Cohort[FY] se Portfolio[FY] aur Decisions[FY] tak do active relationships hain. Dono mein Cohort one side aur fact table many side hai. Single-direction filtering year se facts tak jaati hai.

| Table | Ek row ka meaning | Use |
| --- | --- | --- |
| Cohort | Ek approval fiscal year | FY2010–19 |
| Portfolio | FY, amount band, collateral, product aur business structure ka ek combination | 431,282 resolved approvals |
| Decisions | Test FY aur simulated band ka ek combination | FY2018–19 ke 75,298 test loans |

Decisions ke loans portfolio ka subset hain. Dono table ke counts ko jodne se double counting hogi. Monetary columns cents mein hain. DAX unhe 100 se divide karke USD dikhata hai. Gross loss mein guaranteed aur non-guaranteed balance dono hain. Recoveries aur actual payouts available nahi hain.

## DAX aur relationships practice

1. File > Save As se practice copy banao. Model view mein relationship line double-click karo. From table, To table, Many to one aur Single verify karo. Cancel click karo.
2. Fresh model mein relationship banane ke liye Modeling > Manage relationships > New choose karo. Portfolio[FY] aur Cohort[FY] select karo. Many to one, Single aur Active select karke Save karo. Decisions[FY] ke liye repeat karo.
3. Data pane mein Portfolio expand karo aur Default rate measure select karo. Formula bar mein `Default rate = DIVIDE([Charge-offs], [Resolved loans])` dekho. Model mein 19 measures pehle se hain.
4. Practice ke liye Modeling > New measure select karo. `Practice rate = DIVIDE([Charge-offs], [Resolved loans])` enter karo. Measure tools > Format > Percentage aur 2 decimals choose karo.
5. DAX query view > New query mein [measures.dax](measures.dax) ka poora text paste karke Run click karo. DEFINE ke measures query ke liye hain. EVALUATE ROW unfiltered totals dikhata hai. Expected loans 431,282, defaults 34,491, gross loss $5,360,475,510.17, test loans 75,298 aur recall 2.08% hain.

## Teen pages dobara kaise banayein

Report view mein bottom ka + click karo. Tab double-click karke page rename karo. Har visual ke liye blank canvas click karo, Visualizations se visual choose karo aur Data pane se field drag karo. Format visual > General > Title mein heading set karo. Card values ko poora dekhne ke liye Display units ko None karo.

### Portfolio Overview

1. Insert > Text box mein page heading likho. Slicer choose karke Cohort[FY] ko Field mein drag karo. Slicer settings mein Dropdown rakho. Header ko off aur visual title ko Approval FY rakho.
2. Card choose karke Resolved loans drag karo. Card ko teen baar copy-paste karo. Values mein Charge-offs, Default rate aur Gross loss USD rakho.
3. Line chart choose karo. X-axis mein Cohort[FY], Y-axis mein Default rate rakho. More options > Sort axis > FY > Ascending choose karo.
4. Clustered column chart mein same X-axis aur Gross loss USD Y-axis par rakho.
5. Table mein Portfolio[Structure], Resolved loans, Repaid loans, Charge-offs, Default rate, Approved USD, Gross loss USD aur Loss to approval isi order mein drag karo. Totals on rakho.

### Risk Drivers

1. Text box aur Cohort[FY] list slicer add karo.
2. Chaar cards mein Approved USD, Default rate, Loss per default aur Loss to approval rakho.
3. Clustered bar chart ke Y-axis par Portfolio[Product] aur X-axis par Default rate rakho. Copy-paste karke second chart ki category Portfolio[Collateral] karo.
4. Table mein Portfolio[Size], Resolved loans, Charge-offs, Default rate, Gross loss USD aur Loss per default rakho. Size ascending sort karo.
5. Smallest aur largest bands ke rates 8.75% aur 4.89% hain. Dono ki severity compare karo. Associations se causal effect prove nahi hota.

### Approval Decision

1. Text box mein FY2018–19 test simulation likho. Slicer ke liye Decisions[FY] use karo.
2. Cards mein Test loans, Review loans, Defaults captured aur Repaid rejected rakho.
3. Clustered column chart mein X-axis Decisions[Band] aur Y-axis Band default rate rakho. Second chart mein Y-axis Test gross loss karo.
4. Table mein Decisions[Band], Test loans, Test repaid, Test defaults, Band default rate aur Test gross loss add karo.
5. Unfiltered table mein Approve 68,184, Review 5,996 aur Reject 1,118 verify karo. [Phase 5](../reports/model/findings.md) ke fixed score cutoffs use hue hain. Reject group mein 158 defaults aur 960 repaid loans hain. Test ROC-AUC 0.570 hai. Automatic rejection ke liye performance weak hai. Potential gross savings historical scenario hai.

## Source update

PBIX aur PBIP mein grouped snapshot embedded hai. Home > Refresh usi snapshot ko load karta hai. Raw data update karne ke liye current report ki backup copy rakho. Project generator apne generated report pages aur model definitions dobara likhta hai.

1. Cleaning, SQL aur model outputs updated hone chahiye. Source files `data/processed/loans_clean.csv`, `data/processed/test_scores.csv`, `reports/sql/query_01.csv` aur `reports/model/bands.csv` hain.
2. Desktop mein project close karo. Project root se `python scripts/powerbi.py` run karo.
3. [LoanRisk.pbip](LoanRisk.pbip) open karo. Saath mein LoanRisk.Report aur LoanRisk.SemanticModel folders rehne chahiye. Home > Refresh click karo aur load complete hone do.
4. Updated SQL aur model reports se totals compare karo. F12 > Save as type > Power BI file (*.pbix) choose karo aur nayi copy save karo.

[Official SBA dataset](https://data.sba.gov/dataset/7a-504-foia) · [Microsoft project format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report)
