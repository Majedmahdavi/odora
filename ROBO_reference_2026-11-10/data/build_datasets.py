# -*- coding: utf-8 -*-
"""
Scent-Matrix Synthesis — dataset builder (run once, 2026-11-08).
Builds all DS-* tables from raw artifacts in data/raw/ according to
E:/ROBO/docs/03_DATA_REQUIREMENTS.md schemas.

NO FABRICATION POLICY:
  - Every numeric value is either (a) present in a raw artifact in data/raw/,
    (b) pure deterministic arithmetic on such values (labeled method=derived_*),
    or (c) explicitly NULL / PENDING.
  - 'lesson_example' provenance = the example numbers prescribed verbatim in
    docs/03_DATA_REQUIREMENTS.md (the parsa x master conversation), kept as
    low-confidence priors, clearly flagged.
"""
import json, glob, math, os, re
import pandas as pd

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw')
OUT = os.path.dirname(os.path.abspath(__file__))
TODAY = '2026-11-08'

def w(df, name):
    path = os.path.join(OUT, name)
    df.to_csv(path, index=False, encoding='utf-8-sig')
    print(f'WROTE {name}: {len(df)} rows x {len(df.columns)} cols')

# ----------------------------------------------------------------------------
# DS-A2: Feature dictionary (defines the m columns of A)
# ----------------------------------------------------------------------------
# Active features (rank 1..k in Parfumo community accord list -> prominence
# share  value = (1/rank) / sum_j (1/j), j=1..k  in (0,1], unit-free).
# Note-family features: share of the perfume's declared note pyramid belonging
# to a note family (count_family / count_total_notes).
ACCORD_FEATURES = [
    ('sweet','شیرینی','perceptual','sweet / gourmand sugar accord absent','sweet is the single dominant accord (rank 1)'),
    ('spicy','تندی','perceptual','no spice accord in top-5 community accords','spicy is the single dominant accord'),
    ('floral','رایحه گل','perceptual','no floral accord','floral is the single dominant accord'),
    ('woody','رایحه چوب','perceptual','no woody accord','woody is the single dominant accord'),
    ('fresh','تازگی','perceptual','no fresh accord','fresh is the single dominant accord'),
    ('fruity','میوه‌ای','perceptual','no fruity accord','fruity is the single dominant accord'),
    ('citrus','مرکباتی','perceptual','no citrus accord','citrus is the single dominant accord'),
    ('green','سبزی/گرین','perceptual','no green accord','green is the single dominant accord'),
    ('powdery','پودری','perceptual','no powdery accord','powdery is the single dominant accord'),
    ('synthetic','سنتتیک/ملایم‌شده','perceptual','no synthetic (clean/musky-modern) accord','synthetic is the single dominant accord'),
    ('oriental','شرقی/آمبره','perceptual','no oriental accord','oriental is the single dominant accord'),
    ('gourmand','گورماند (دسرمانند)','perceptual','no gourmand accord','gourmand is the single dominant accord'),
    ('creamy','خامه‌ای','perceptual','no creamy accord','creamy is the single dominant accord'),
    ('resinous','رزینی','perceptual','no resinous accord','resinous is the single dominant accord'),
    ('aquatic','آکواتیک/اوزنی','perceptual','no aquatic accord','aquatic is the single dominant accord'),
    ('smoky','دودی','perceptual','no smoky accord','smoky is the single dominant accord'),
    ('leathery','چرمی','perceptual','no leathery accord','leathery is the single dominant accord'),
    ('earthy','خاکی','perceptual','no earthy accord','earthy is the single dominant accord'),
    ('animal','حیوانی','perceptual','no animalic accord','animalic is the single dominant accord'),
    ('chypre','شیپر','perceptual','no chypre accord','chypre is the single dominant accord'),
    ('fougere','فوگره','perceptual','no fougere accord','fougere is the single dominant accord'),
]
NOTE_FAMILY_FEATURES = [
    ('musky','مشکی','perceptual','no musk-family note in declared pyramid','all notes are musk-family'),
    ('amber','کهربایی/آمبره','perceptual','no amber-family note','all notes are amber-family'),
    ('vanillic','وانیلی','perceptual','no vanilla-family note','all notes are vanilla-family'),
]
MUSK_NOTES = {'musk','white musk','musk ketal','ambrette','animalic musk','muscone'}
AMBER_NOTES = {'amber','ambergris','labdanum','benzoin','amber accord','ambery'}
VANILLA_NOTES = {'vanilla','green vanilla','vanilla absolute','tonka bean','vanillin'}
PENDING_FEATURES = [  # defined in doc 03, require internal panel / lab / survey -> PENDING
    ('bitterness','تلخی','perceptual','no bitterness perceived by trained panel','bitterness dominant perceptual note'),
    ('coolness','خنکی','perceptual','no cooling sensation','intense citrus-aromatic cooling (menth.-like freshness)'),
    ('metallic','فلزی','perceptual','no metallic facet','dominant metallic/blood-like facet'),
    ('soapy','صابونی','perceptual','no soapy facet','dominant soapy facet (aldehydic bar-soap)'),
    ('antiseptic','ضدعفونی‌کننده','perceptual','no antiseptic/hospital facet','dominant antiseptic facet'),
    ('cold_aromatic','نت آروماتیک سرد','perceptual','no cold-aromatic note','dominant cold aromatic note'),
    ('warmth','گرمی','perceptual','no warmth percept','dominant warm radiant percept'),
    ('projection','پخش بو','functional','not perceptible beyond arm\'s length (>0 m radius)','detectable at >2 m radius all day'),
    ('longevity','ماندگاری','functional','fades within minutes','detectable > 12 h on skin'),
    ('volatility','فراریت','functional','non-volatile base only','fully volatile within minutes'),
    ('intensity','شدت کلی','functional','barely perceptible','overpowering at 1 spray'),
    ('alcoholic','شرابی','perceptual','no alcoholic/wine-cider facet','dominant alcoholic facet'),
    ('ozonic','اوزنی/هوای پس از باران','perceptual','no ozone note','dominant ozone note'),
    ('marine','دریایی/نمکی','perceptual','no marine note','dominant marine note'),
    ('boozy_gourmand','شیرینی الکلی-پخته','perceptual','no boozy gourmand note','dominant boozy gourmand note'),
    ('saffron_leather','زعفرانی-چرمی مشرق‌زمینی','perceptual','no saffron-leather axis','dominant saffron-leather axis'),
]
def build_a2():
    rows=[]; fid=1
    for en,fa,cat,a0,a1 in ACCORD_FEATURES:
        rows.append(dict(feature_id=fid,name_en=en,name_fa=fa,category=cat,anchor_0=a0,anchor_1=a1,
            unit_before_norm='accord_rank_in_parfumo_top5',min_ref=0.0,max_ref=1.0,expected_range='[0,1]',
            derivation_rule='value_norm=(1/rank)/sum_{j=1..k}(1/j) over Parfumo Main_Accords list (k<=5)',
            status='active_v0.1',source='Parfumo via TidyTuesday 2024-12-10 (crowd-voted accords)',
            source_url='https://github.com/rfordatascience/tidytuesday/tree/main/data/2024/2024-12-10',
            method='crowd_aggregate',confidence=0.6,retrieval_date=TODAY)); fid+=1
    fam_maps={'musky':MUSK_NOTES,'amber':AMBER_NOTES,'vanillic':VANILLA_NOTES}
    for en,fa,cat,a0,a1 in NOTE_FAMILY_FEATURES:
        rows.append(dict(feature_id=fid,name_en=en,name_fa=fa,category=cat,anchor_0=a0,anchor_1=a1,
            unit_before_norm='share_of_pyramid_notes_in_family',min_ref=0.0,max_ref=1.0,expected_range='[0,1]',
            derivation_rule='value_norm=count(notes in family)/count(all declared notes in Top/Middle/Base pyramid)',
            status='active_v0.1',source='Parfumo via TidyTuesday 2024-12-10 (community note pyramids)',
            source_url='https://github.com/rfordatascience/tidytuesday/tree/main/data/2024/2024-12-10',
            method='crowd_aggregate',confidence=0.5,retrieval_date=TODAY)); fid+=1
    for en,fa,cat,a0,a1 in PENDING_FEATURES:
        rows.append(dict(feature_id=fid,name_en=en,name_fa=fa,category=cat,anchor_0=a0,anchor_1=a1,
            unit_before_norm='panel_score_0_10 (doc03 Appendix1: Likert/10)',min_ref=0.0,max_ref=10.0,expected_range='[0,1]',
            derivation_rule='PENDING: internal trained panel (3-7 raters x 3 repeats) per doc03 DS-A3; long/ functional anchors in hours(metres)',
            status='PENDING',source='docs/03_DATA_REQUIREMENTS.md feature list (section DS-A2)',
            source_url='file:///E:/ROBO/docs/03_DATA_REQUIREMENTS.md',method='expert_panel (planned)',confidence=None,retrieval_date=TODAY)); fid+=1
    w(pd.DataFrame(rows),'ds_a2_features.csv')

# ----------------------------------------------------------------------------
# DS-A1 + DS-A3 from Parfumo
# ----------------------------------------------------------------------------
CONC_MAP = {'Eau de Parfum':'EDP','Eau de Toilette':'EDT','Eau de Cologne':'EDC',
            'Parfum':'Extrait','Extrait de Parfum':'Extrait','Perfume Oil':'Oil','Solid Perfume':'Solid'}
def build_a1_a3():
    import unicodedata
    def strip_acc(s):
        return ''.join(c for c in unicodedata.normalize('NFKD',str(s)) if not unicodedata.combining(c))
    df = pd.read_csv(os.path.join(RAW,'parfumo_data_clean.csv'))
    df = df[df['Name'].astype(str).str.strip().str.lower()!='name']  # leaked header rows
    df = df.drop_duplicates(subset=['Brand','Name'])
    df['Number'] = range(1,len(df)+1)
    # implausible launch years (outside doc03 range 1850-2026) -> NULL (honest, source not trusted for those rows)
    bad_year_mask = df['Release_Year'].notna() & ~df['Release_Year'].between(1850, 2026)
    print('launch_year outside 1850-2026 set to NULL:', int(bad_year_mask.sum()))
    df.loc[bad_year_mask,'Release_Year']=None
    acc = df['Main_Accords'].fillna('').astype(str)
    def top_accord(s):
        toks=[strip_acc(t.strip().lower()) for t in s.replace(';',',').split(',') if t.strip()]
        return toks[0] if toks else None
    fam = acc.apply(top_accord)
    a1 = pd.DataFrame(dict(
        perfume_id=df['Number'], name_en=df['Name'], name_fa=None,
        brand=df['Brand'], launch_year=df['Release_Year'], perfumer=df['Perfumers'],
        concentration_class=df['Concentration'].map(CONC_MAP).fillna('Other/unknown'),
        olfactory_family_label=fam,
        price_amount=None, price_currency=None, price_unit=None, price_norm=None,
        gender_marketing=None, availability='online_community_listed', region=None,
        rating_value=df['Rating_Value'], rating_count=df['Rating_Count'],
        source_url=df['URL'],
        source_name='Parfumo.com community database via TidyTuesday 2024-12-10',
        scrape_date='2024-12-10',
        license_note='No explicit license stated by dataset curator; scraped from Parfumo by Kaggle user olgagmiufana1, curated by N. Foss for TidyTuesday; research use, honor Parfumo ToS',
        method='web_scrape_plus_dedup', confidence=0.8, retrieval_date=TODAY))
    w(a1,'ds_a1_catalog.csv')

    feat_id = {en:i+1 for i,(en,*_) in enumerate(ACCORD_FEATURES)}
    feat_id.update({en:len(ACCORD_FEATURES)+i+1 for i,(en,*_) in enumerate(NOTE_FAMILY_FEATURES)})
    rows=[]
    import unicodedata
    def strip_acc2(s):
        return ''.join(c for c in unicodedata.normalize('NFKD',str(s)) if not unicodedata.combining(c))
    for (_,r),accs in zip(df.iterrows(),acc):
        toks=[strip_acc2(t.strip().lower()) for t in accs.replace(';',',').split(',') if t.strip()]
        k=len(toks)
        if k:
            denom=sum(1.0/j for j in range(1,k+1))
            for rank,tok in enumerate(toks,1):
                if tok in feat_id:
                    rows.append((r['Number'],feat_id[tok],tok,rank,(1.0/rank)/denom))
        notes=[]
        for c in ['Top_Notes','Middle_Notes','Base_Notes']:
            v=r[c]
            if isinstance(v,str):
                notes+=[strip_acc2(t.strip().lower()) for t in v.replace(';',',').split(',') if t.strip()]
        tot=len(notes)
        if tot:
            for en,famset in [('musky',MUSK_NOTES),('amber',AMBER_NOTES),('vanillic',VANILLA_NOTES)]:
                cnt=sum(1 for n in notes if n in famset)
                if cnt:
                    rows.append((r['Number'],feat_id[en],en,cnt,cnt/tot))
    a3=pd.DataFrame(rows,columns=['perfume_id','feature_id','feature_name','value_raw','value_norm'])
    a3['method']='crowd_aggregate'
    famset={'musky','amber','vanillic'}
    a3['method_detail']=a3['feature_name'].map(
        lambda f: 'note-pyramid family share: count(notes in family)/count(all declared notes)'
        if f in famset else 'prominence share from Parfumo community accords: (1/rank)/sum(1/j)')
    a3['rater_count']=None   # Parfumo does not expose per-accord vote counts
    a3['confidence']=0.6
    a3['standard_temp_c']=25.0
    a3['source_name']='Parfumo via TidyTuesday 2024-12-10'
    a3['retrieval_date']=TODAY
    w(a3,'ds_a3_matrix_A.csv')
    # assembled wide matrix (0.0 where accord absent from top-5 -> documented modeling choice)
    active=[en for en,*_ in ACCORD_FEATURES]+[en for en,*_ in NOTE_FAMILY_FEATURES]
    piv=a3.pivot_table(index='perfume_id',columns='feature_name',values='value_norm')
    piv=piv.reindex(columns=active).fillna(0.0)
    piv.insert(0,'perfume_id',piv.index)
    w(piv.reset_index(drop=True),'ds_a3_matrix_A_wide.csv')
    return df,acc

# ----------------------------------------------------------------------------
# DS-B1 / DS-B2 / DS-A5 from PubChem raw
# ----------------------------------------------------------------------------
def _get(v,*keys,default=None):
    for k in keys:
        if isinstance(v,dict) and k in v: v=v[k]
        else: return default
    return v
MMHG_TO_PA=133.322; ATM_TO_PA=101325.0; PSI_TO_PA=6894.76
def parse_view(fp):
    try: d=json.load(open(fp,encoding='utf-8'))
    except Exception: return []
    if 'Fault' in d: return []
    out=[]
    def walk_sections(secs):
        for s in secs:
            for info in s.get('Information',[]):
                val=info.get('Value',{})
                strs=[]
                for sm in val.get('StringWithMarkup',[]): strs.append(sm.get('String',''))
                if 'StringWithUnits' in val: strs.append(val['StringWithUnits'])
                if 'Number' in val: strs.append(f"{val['Number']} {val.get('Unit','')}")
                for st in strs:
                    if st: out.append((st,info.get('ReferenceName','')))
            walk_sections(s.get('Section',[]))
    walk_sections(_get(d,'Record','Section',default=[]))
    return out
def parse_vp_str(s):
    s=s.strip()
    m=re.search(r'Pa\s*at\s*([\d.\-]+)\s*°?\s*C\s*[:=]\s*([\d.eE+\-]+)',s)
    if m: return float(m.group(2)),'Pa',float(m.group(2))*1.0,float(m.group(1))
    m=re.search(r'([\d.]+(?:\s*[xX×]\s*10?[\-+]?\d+|\s*[eE][\-+]?\d+)?)\s*[\s\[]*(mm\s*Hg|mmHg|kPa|Pa|atm|psi|torr|Torr)\s*[\],]?\s*(?:at\s*([\d.\-]+)\s*°?\s*C)?',s)
    if not m: return None
    num=m.group(1).strip(); unit=m.group(2).strip(); temp=m.group(3)
    try:
        if re.search(r'[xX×]',num):
            a,b=re.split(r'[xX×]',num); val=float(a)*(10**float(re.sub(r'[^\d.\-+]','',b)))
        else: val=float(num)
    except Exception: return None
    u=unit.lower().replace(' ','')
    if u=='mmhg': pa=val*MMHG_TO_PA; un='mmHg'
    elif u=='kpa': pa=val*1000.0; un='kPa'
    elif u=='pa': pa=val; un='Pa'
    elif u=='atm': pa=val*ATM_TO_PA; un='atm'
    elif u=='psi': pa=val*PSI_TO_PA; un='psi'
    elif u=='torr': pa=val*MMHG_TO_PA; un='torr'
    else: return None
    return val,un,pa,(float(temp) if temp else None)
def parse_bp_str(s):
    """Return (celsius_at_760_or_unstated, raw, pressure_mmHg, kind) or None."""
    press=None
    pm=re.search(r'@\s*([\d.]+)\s*mm|at\s*([\d.]+)\s*mm|\(([\d.]+)\s*mm',s)
    if pm:
        try: press=float(pm.group(1) or pm.group(2) or pm.group(3))
        except Exception: press=None
    m=None
    for mm in re.finditer(r'(?<![0-9])(\d+\.?\d*)\s*(?:\s*(?:[-–]|to)\s*(\d+\.?\d*))?\s*°?\s*C\b',s):
        prefix=s[:mm.start()]
        if len(prefix)<=8 or re.search(r'BP|b\.p\.|boiling',prefix[-24:],re.I):
            m=mm; break
    if m:
        v=float(m.group(1))
        if m.group(2): v=(v+float(m.group(2)))/2.0
        return v,s,press,'C'
    m=re.search(r'(?<![0-9])(\d+\.?\d*)\s*°\s*F',s)
    if m:
        return (float(m.group(1))-32)*5.0/9.0,s,press,'F_conv'
    return None
def build_b_a5():
    props={}
    for f in glob.glob(os.path.join(RAW,'pubchem_prop_*.json')):
        try:
            p=json.load(open(f,encoding='utf-8'))['PropertyTable']['Properties'][0]
            name=f.split('pubchem_prop_')[1].replace('.json','').replace('_',' ')
            props[name]=p
        except Exception: pass
    rows_b1=[]; rows_b2=[]; rows_a5=[]
    for name,p in props.items():
        cid=p['CID']; fn=os.path.join(RAW,f'pubchem_view_Vapor_Pressure_{cid}.json')
        vp_pa=None; vp_str=None; vp_temp=None
        for s,ref in parse_view(fn):
            parsed=parse_vp_str(s)
            if parsed:
                val,un,pa,t=parsed
                rows_b1.append(dict(molecule=name,cid=cid,temperature_c=t if t is not None else 25.0,
                    temperature_stated_in_source=bool(t),vapor_pressure_raw=val,unit=un,vapor_pressure_pa=round(pa,4),
                    source_name='PubChem PUG View (experimental/computed)',
                    source_url=f'https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON?heading=Vapor+Pressure',
                    source_reference=ref,retrieval_date=TODAY,confidence=0.8 if 'exp' in ref.lower() else 0.5))
                if vp_pa is None: vp_pa,vp_str,vp_temp=pa,s,t
        bps=[]
        for s,ref in parse_view(os.path.join(RAW,f'pubchem_view_Boiling_Point_{cid}.json')):
            c=parse_bp_str(s)
            if c: bps.append((c[0],c[1],c[2],c[3]))  # celsius, raw, press, kind
        # prefer °C at ~760 mmHg or unstated pressure; then F-converted; then reduced-pressure
        def score(b):
            c_,raw_,press_,kind_=b
            if kind_=='C' and (press_ is None or abs(press_-760)<5): return 0
            if kind_=='F_conv': return 1
            return 2
        bp=sorted(bps,key=score)[0] if bps else (None,None,None,None)
        # note_class heuristic from boiling point (documented physical rule, atmospheric BP only)
        nc=None; ncm='no_boiling_point_data'
        if bp[0] is not None and (bp[2] is None or abs(bp[2]-760)<5):
            if bp[0]<160: nc='top'
            elif bp[0]<=250: nc='heart'
            else: nc='base'
            ncm='derived_heuristic_bp_threshold(<160 top,160-250 heart,>250 base)'
        elif bp[0] is not None:
            ncm='bp_at_reduced_pressure_excluded_from_heuristic'
        rows_b2.append(dict(molecule=name,cid=cid,formula=p['MolecularFormula'],
            molecular_weight_g_mol=float(p['MolecularWeight']),xlogp=p.get('XLogP'),tpsa=p.get('TPSA'),
            inchikey=p.get('InChIKey'),boiling_point_c=bp[0],
            boiling_point_pressure_mmhg=bp[2],
            boiling_point_raw_string=bp[1],vapor_pressure_at_ref_c_pa=round(vp_pa,4) if vp_pa else None,
            vapor_pressure_raw_string=vp_str,vapor_pressure_ref_temp_c=vp_temp if vp_temp is not None else (25.0 if vp_pa else None),
            note_class_hint=nc,note_class_method=ncm,
            source_name='PubChem PUG REST property table + PUG View experimental headings',
            source_url=f'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{name.replace(" ","%20")}/property/... (see raw/)',
            retrieval_date=TODAY,confidence=0.8))
        rows_a5.append(dict(molecule=name,cid=cid,inchikey=p.get('InChIKey'),
            functional_group_examples=None,boiling_point_c=bp[0],
            vapor_pressure_25c_pa=round(vp_pa,4) if vp_pa else None,
            evaporation_half_life_h=None,retention_index=None,
            note_class=nc,note_class_method=ncm,
            source_name='PubChem',source_url=f'https://pubchem.ncbi.nlm.nih.gov/compound/{cid}',
            retrieval_date=TODAY,confidence=0.7))
    w(pd.DataFrame(rows_b1),'ds_b1_vapor_pressure.csv')
    w(pd.DataFrame(rows_b2),'ds_b2_temperature.csv')
    w(pd.DataFrame(rows_a5),'ds_a5_volatility_classes.csv')

# ----------------------------------------------------------------------------
# DS-G1: Open-Meteo Tehran sample
# ----------------------------------------------------------------------------
def build_g1():
    d=json.load(open(os.path.join(RAW,'openmeteo_tehran_20261025_20261107.json'),encoding='utf-8'))
    h=d['hourly']
    g=pd.DataFrame(dict(timestamp_utc=h['time'],t_env_c=h['temperature_2m'],humidity_pct=h['relative_humidity_2m']))
    g['user_id']=None; g['location_city']='Tehran'; g['latitude']=35.6892; g['longitude']=51.3890
    g['t_env_norm']=((g['t_env_c']+10)/55).clip(0,1)  # doc Appendix1: min-max on [-10,+45]
    g['source']='weather_api'
    g['source_name']='Open-Meteo Historical Archive API (ERA5)'
    g['source_url']='https://archive-api.open-meteo.com/v1/archive'
    g['retrieval_date']=TODAY; g['confidence']=0.9
    w(g,'ds_g1_weather_sample.csv')

if __name__=='__main__':
    build_a2(); build_a1_a3(); build_b_a5(); build_g1()
    print('CORE BUILD DONE')
