#!/usr/bin/env python3
"""Reproduce selected Medicare Part D gross spending trends from 2024 CMS release.

Run from repository root: python analysis/spending_analysis.py
Uses only observed aggregated CMS data; no simulated observations.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.units import inch

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT/'data'
FIG = ROOT/'figures'
REPORT = ROOT/'report'
BRANDS = ['Ozempic','Jardiance','Trulicity']
YEARS = list(range(2020, 2025))
COLORS = ['#235E91','#2B8067','#C0783B']


def source_data():
    raw = pd.read_csv(DATA/'cms_partd_spending_by_drug_2024.csv', low_memory=False)
    expected = {'Brnd_Name','Mftr_Name'} | {f'{var}_{yr}' for yr in YEARS for var in ('Tot_Spndng','Tot_Clms')}
    missing = expected - set(raw.columns)
    if missing:
        raise ValueError('Missing expected CMS columns: ' + ', '.join(sorted(missing)))
    if raw.shape != (14536, 46):
        print(f'NOTE: data shape differs from 2024 release: {raw.shape}; recheck source documentation')
    selected=[]
    for brand in BRANDS:
        subset=raw[(raw.Brnd_Name.str.strip().str.casefold()==brand.casefold()) &
                   (raw.Mftr_Name.str.strip().str.casefold()=='overall')]
        if len(subset)!=1:
            raise ValueError(f'{brand}: expected one Overall aggregation row, found {len(subset)}')
        r=subset.iloc[0]
        for yr in YEARS:
            s=float(r[f'Tot_Spndng_{yr}'])
            q=float(r[f'Tot_Clms_{yr}'])
            if not np.isfinite(s) or not np.isfinite(q) or q <=0:
                raise ValueError(f'Missing/suppressed/non-positive data: {brand} {yr}')
            selected.append({'drug':brand,'year':yr,'spending':s,'claims':q,
                             'spending_per_fill':s/q,'spending_billion':s/1e9,
                             'claims_million':q/1e6})
    return raw, pd.DataFrame(selected)


def decompose(df):
    rows=[]
    for brand in BRANDS:
        d=df[df.drug.eq(brand)].set_index('year')
        a,z=d.loc[2020],d.loc[2024]
        q0,q1=a['claims'],z['claims']
        p0,p1=a['spending_per_fill'],z['spending_per_fill']
        delta = z['spending']-a['spending']
        v0=(q1-q0)*p0
        p1eff=q1*(p1-p0)
        v1=(q1-q0)*p1
        p0eff=q0*(p1-p0)
        symv=(v0+v1)/2
        symp=(p0eff+p1eff)/2
        assert np.isclose(symv+symp,delta,rtol=1e-12,atol=1e-3)
        assert np.isclose(v0+p1eff,delta,rtol=1e-12,atol=1e-3)
        rows.append({'drug':brand,'spending_2020':a['spending'],'spending_2024':z['spending'],
                     'claims_2020':q0,'claims_2024':q1,
                     'per_fill_2020':p0,'per_fill_2024':p1,
                     'delta_spending':delta,'pct_spending_change':(z['spending']/a['spending']-1)*100,
                     'volume_effect_base2020':v0,'per_fill_effect_base2024':p1eff,
                     'volume_effect_base2024':v1,'per_fill_effect_base2020':p0eff,
                     'volume_effect_symmetric':symv,'per_fill_effect_symmetric':symp,
                     'volume_share_of_change_pct':symv/delta*100})
    return pd.DataFrame(rows)


def chart_theme(ax,title,ylab):
    ax.set_title(title,loc='left',fontsize=14,fontweight='bold',pad=18,color='#122D42')
    ax.set_ylabel(ylab,fontsize=10,color='#253F51')
    ax.set_xticks(YEARS)
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['left','bottom']].set_color('#A8B9C5')
    ax.tick_params(colors='#3D5360')
    ax.grid(axis='y',alpha=.20)
    ax.set_axisbelow(True)

def save(fig,p):
    fig.savefig(FIG/p,dpi=180,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def charts(df,dcomp):
    for field,filename,title,ylab,factor in [
        ('spending','spending_trends.png','Gross Medicare Part D spending | 2020–2024','Gross spending (USD billions)',1e9),
        ('claims','utilization_trends.png','Medicare Part D prescription fills | 2020–2024','Prescription fills (millions)',1e6)]:
        fig,ax=plt.subplots(figsize=(10.4,5.6))
        for drug,color in zip(BRANDS,COLORS):
            d=df[df.drug.eq(drug)].sort_values('year')
            ax.plot(d.year,d[field]/factor,color=color,marker='o',linewidth=2.8,markersize=7,label=drug)
            last=d.iloc[-1]
            ax.annotate(f'{last[field]/factor:.2f}',xy=(2024,last[field]/factor),xytext=(6,0),textcoords='offset points',fontsize=9,color=color,va='center')
        chart_theme(ax,title,ylab)
        ax.set_xlim(2019.75,2024.45)
        ax.set_ylim(0,max(df[field]/factor)*1.16)
        ax.legend(frameon=False,loc='upper left',ncol=3,bbox_to_anchor=(0,1.00))
        fig.text(.10,.012,'Source: CMS Part D Spending by Drug (2024 release)  |  Gross spending is not rebate-adjusted',fontsize=8,color='#637584')
        fig.subplots_adjust(bottom=.16,top=.85)
        save(fig,filename)

    fig,ax=plt.subplots(figsize=(10.4,5.7))
    xx=np.arange(len(BRANDS))
    vols=dcomp.set_index('drug').loc[BRANDS,'volume_effect_symmetric'].to_numpy()/1e9
    perf=dcomp.set_index('drug').loc[BRANDS,'per_fill_effect_symmetric'].to_numpy()/1e9
    ax.bar(xx,vols,color='#235E91',width=.54,label='Fill-volume component')
    ax.bar(xx,perf,bottom=vols,color='#C0783B',width=.54,label='Average spending-per-fill component')
    for x,v,p in zip(xx,vols,perf):
        ax.text(x,v+p+.15,f'+${v+p:.2f}B',ha='center',fontsize=11,fontweight='bold',color='#122D42')
    ax.set_xticks(xx,BRANDS,fontsize=11)
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['left','bottom']].set_color('#A8B9C5')
    ax.grid(axis='y',alpha=.18)
    ax.set_axisbelow(True)
    ax.set_ylim(0,max(vols+perf)*1.18)
    ax.set_ylabel('Change in gross spending (USD billions)',fontsize=10)
    ax.set_title('Decomposing the 2020–2024 spending increase',loc='left',fontsize=14,fontweight='bold',pad=20,color='#122D42')
    ax.legend(frameon=False,loc='upper left',ncol=2)
    fig.text(.10,.01,'Symmetric additive accounting decomposition; NOT causal. Values based on gross drug cost (CMS 2024 release).',fontsize=8,color='#637584')
    fig.subplots_adjust(bottom=.15,top=.85)
    save(fig,'spending_decomposition.png')


def pdf_brief(df,dcomp):
    doc=SimpleDocTemplate(str(REPORT/'executive_summary.pdf'),pagesize=(8.5*inch,11*inch),
                          leftMargin=.73*inch,rightMargin=.73*inch,
                          topMargin=.65*inch,bottomMargin=.59*inch)
    sty=getSampleStyleSheet()
    styles={
      'eyebrow':ParagraphStyle('eyebrow',fontName='Helvetica-Bold',fontSize=9,textColor=colors.HexColor('#237A82'),leading=12,spaceAfter=8),
      'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=17.5,textColor=colors.HexColor('#183047'),leading=22,spaceAfter=7),
      'sub':ParagraphStyle('sub',fontName='Helvetica',fontSize=9,textColor=colors.HexColor('#596E7B'),leading=13,spaceAfter=16),
      'head':ParagraphStyle('head',fontName='Helvetica-Bold',fontSize=10,textColor=colors.HexColor('#173C57'),leading=14,spaceBefore=15,spaceAfter=7),
      'body':ParagraphStyle('body',fontName='Helvetica',fontSize=9.1,textColor=colors.HexColor('#2E414C'),leading=14,spaceAfter=5),
      'small':ParagraphStyle('small',fontName='Helvetica',fontSize=7.6,textColor=colors.HexColor('#657987'),leading=11,spaceAfter=4),
    }
    story=[Paragraph('CMS MEDICARE PART D  /  HEOR CASE STUDY',styles['eyebrow']),
           Paragraph('Selected drug spending and utilization, 2020–2024',styles['title']),
           Paragraph('A reproducible analysis of CMS public administrative data  |  December 2026',styles['sub']),
           Paragraph('Executive takeaway',styles['head'])]
    # link explicitly to descriptive effect
    story.append(Paragraph('Gross Part D spending grew for all three selected brands. Across Ozempic, Jardiance, and Trulicity, increases in prescription-fill counts represented the majority of the observed spending change in a symmetric accounting decomposition. These estimates describe <b>gross</b> spending, not rebates-adjusted payer costs or clinical value.',styles['body']))
    story.append(Paragraph('Five-year comparison',styles['head']))
    head=['Drug','2020 gross','2024 gross','Change','Volume part','Per-fill part']
    table=[head]
    for brand in BRANDS:
        r=dcomp[dcomp.drug.eq(brand)].iloc[0]
        table.append([brand,f"${r.spending_2020/1e9:.2f}B",f"${r.spending_2024/1e9:.2f}B",f"+${r.delta_spending/1e9:.2f}B",f"+${r.volume_effect_symmetric/1e9:.2f}B",f"+${r.per_fill_effect_symmetric/1e9:.2f}B"])
    tab=Table(table,colWidths=[1.03*inch,.93*inch,.93*inch,.91*inch,1.08*inch,1.06*inch],rowHeights=[.37*inch]+[.43*inch]*3)
    tab.setStyle(TableStyle([
      ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#173C57')),
      ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
      ('FONTNAME',(0,1),(0,-1),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8.3),
      ('ALIGN',(1,0),(-1,-1),'RIGHT'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
      ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F2F6F8'),colors.white]),
      ('LINEBELOW',(0,-1),(-1,-1),.6,colors.HexColor('#AFC2CA')),
      ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
    ]))
    story.extend([tab,Spacer(1,6*1),Paragraph('Source: CMS 2024 release, overall drug aggregates. Components are based on a symmetric, exact decomposition of the 2020–2024 difference; totals may differ by $0.01B due to rounding.',styles['small'])])
    story.append(Paragraph('Method and reproducibility',styles['head']))
    story.append(Paragraph('For each brand-year, gross spending <b>S</b> and fill count <b>Q</b> come from CMS aggregate fields; mean spending per fill is <b>P = S/Q</b>. The change in spending is partitioned as <b>(Q24 - Q20)(P20 + P24)/2</b> (volume) plus <b>(P24 - P20)(Q20 + Q24)/2</b> (spending per fill). The identity adds exactly to S24 - S20. Source data, R/Python scripts, summary CSVs, and figures are included in the repository.',styles['body']))
    story.append(Paragraph('What these data cannot show',styles['head']))
    story.append(Paragraph('Medicare Part D gross costs include plan and beneficiary payments but exclude manufacturer rebates and other price concessions. A prescription fill is not a standardized dose or a patient; average gross spending per fill is not the net price of a drug. Changes may reflect dose, fill length, formulary composition, clinical use, or other factors. The chosen brands do not constitute a controlled treatment comparison. No causal or cost-effectiveness conclusions can be drawn.',styles['body']))
    story.append(Paragraph('Next research step',styles['head']))
    story.append(Paragraph('Extend the analysis to a prespecified therapeutic class and add standardized utilization, clinical outcomes, and (where available) net expenditure measures before developing market-access or cost-effectiveness recommendations.',styles['body']))
    story.append(Spacer(1,7))
    story.append(Paragraph('SOURCE  CMS Medicare Part D Spending by Drug, 2024 release (2020–2024); Methodology and Data Dictionary (June 2026). Prepared by Yiwen Hu for a reproducible educational portfolio project.',styles['small']))
    doc.build(story)


def main():
    for directory in [FIG,REPORT]:directory.mkdir(parents=True,exist_ok=True)
    raw,df=source_data()
    dcomp=decompose(df)
    df.to_csv(DATA/'analysis_results.csv',index=False,float_format='%.8f')
    dcomp.to_csv(DATA/'decomposition_results.csv',index=False,float_format='%.8f')
    charts(df,dcomp)
    pdf_brief(df,dcomp)
    print('CMS source:',raw.shape,'rows/columns')
    print(dcomp[['drug','delta_spending','volume_effect_symmetric','per_fill_effect_symmetric']].to_string(index=False))
    print('Completed: figures/*.png, data/*results.csv, report/executive_summary.pdf')

if __name__=='__main__':main()
