"""Build an explicit, reproducible set of 200 bottle profiles; never alter perfume data."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
SOURCE=Path(r'C:\Users\PCMOD\Desktop\test fork\odora-bottles')
PALETTES={
 'pale':('#c4b879','#f2e8bd'),'amber':('#a46d2e','#e6bd70'),
 'yellow':('#c5a33c','#eddb89'),'black':('#111516','#313739'),
 'blue':('#16416c','#498dc2'),'sky':('#7eaebe','#c6dfe3'),
 'green':('#164433','#55775a'),'mint':('#8dbaa2','#d4e3b9'),
 'navy':('#131f36','#3b4b67'),'brown':('#37261c','#9a663f'),
 'red':('#5c1823','#ae3546'),'pink':('#c2869e','#ecd0d5'),
 'violet':('#483269','#656fb1'),'lavender':('#acadc9','#d3d7e1'),
 'gold':('#a47b32','#ebd28b'),'silver':('#8e979a','#dce2dc'),
 'grey':('#737b7d','#b9c2bd'),'pearl':('#c0c6c5','#e8e1d3'),
 'cream':('#d0c4a1','#eee7cf'),'white':('#d6d8d2','#f5f4eb'),
 'smoke':('#464d50','#95a3a3'),'clear':('#b0c6c3','#e0e7dd'),
 'orange':('#ca511a','#f28f3c'),'turquoise':('#428a93','#9fc7c4'),
 'peach':('#d1a081','#e8d4b4'),'red-black':('#16131a','#ad3154'),
}
METALS={**PALETTES,'taupe':('#9e9380','#d4cbbb'),'wood':('#423026','#80634c'),'copper':('#9a6041','#d7a077')}
# width, body height, depth, top, cap width, cap height
FORMS={
 'rect':(88,142,44,60,50,36),'wide':(112,118,48,84,56,36),'dior':(94,140,46,62,54,36),
 'flask':(104,136,48,66,48,35),'round':(88,136,88,66,50,36),
 'faceted':(99,137,49,65,51,36),'issey':(108,143,37,59,48,40),
 'clive':(105,132,48,70,52,52),'xerjoff':(106,122,49,80,54,59),
 'am-man':(107,130,52,72,76,41),'am-woman':(113,122,52,80,80,54),
 'roja':(112,120,48,82,56,38),'ideal':(114,121,45,81,56,37),
 'prada':(100,140,52,62,44,35),'venice':(87,146,45,56,42,39),
 'kl':(100,146,42,56,45,36),'shl':(94,126,46,76,48,56),'valentino':(105,136,53,66,47,36),
 'ysl':(96,123,96,79,92,43),'tall':(70,155,38,47,48,32),
 'versace':(107,135,49,67,49,36),'boss-her':(113,121,52,81,44,32),
 'can':(61,144,61,58,61,38),'slender-round':(53,159,53,43,43,26),
 'capsule':(67,145,67,57,67,39),'oil':(65,116,65,86,43,58),
 'oval':(101,132,48,70,48,35),'disc':(127,123,40,79,43,38),
 'drop':(83,158,38,44,26,25),'asymmetric':(99,153,43,49,26,29),
 'bvlgari':(101,145,50,57,89,38),'armaf':(104,136,50,66,52,37),
 'ultra':(126,91,51,111,99,20),'cone':(92,166,65,36,44,24),
 'waisted':(73,154,40,48,49,30),'sail':(103,160,47,42,26,23),
 'wave':(66,158,35,44,35,25),
}

def build():
    selected=json.loads((HERE/'selected.json').read_text(encoding='utf-8'))
    previous=json.loads((SOURCE/'catalog-data.js').read_text(encoding='utf-8-sig').split('=',1)[1].strip().rstrip(';'))
    # A rerun after installation keeps only the 112 preceding profiles.
    target_ids={p['id'] for p in selected}
    previous=[p for p in previous if p['id'] not in target_ids]
    rows=[line.split('|') for line in (HERE/'designs.txt').read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')]
    assert len(rows)==200 and {int(r[0]) for r in rows}==set(range(200))
    new=[]
    for number,form,palette,cap,capcolor,finish,label in rows:
        i=int(number); record=selected[i]
        w,h,d,top,cw,ch=FORMS[form]; color,light=PALETTES[palette]; c,cl=METALS[capcolor]
        ink='#f0e7d2' if palette in ['black','navy','blue','green','brown','red','violet','red-black'] else '#282b23'
        if finish=='gold-ink': ink='#e0c177'
        if finish=='silver-ink': ink='#e2e4df'
        if finish=='yellow-ink': ink='#e2c84b'
        if finish=='red-ink': ink='#843b32'
        p={k:record[k] for k in ['id','name','brand','gender']}
        p.update(renderer='library-v1',form=form,shape=form,detail='library-v1',width=w,height=h,depth=d,top=top,
            color=color,light=light,capStyle=cap,cap=c,capLight=cl,capWidth=cw,capHeight=ch,
            finish=finish,labelName=label,ink=ink,accent=cl)
        if form in ['am-man','am-woman']:p['ornament']='crest';p['labelPosition']=.48
        elif form=='clive':p['labelPosition']=.27
        elif form=='roja':p['labelPosition']=.30
        elif form=='dior':p['labelPosition']=.59
        if finish in ['horse','lion','leaf','sun','fern','double-g','v-mark','star','star-window','horseshoe','chain','kajal','portrait','rope','coil','medallion']:
            p['ornament']=finish;p['labelPosition']=.50
        if finish=='fluted-crest':p['ornament']='crest';p['labelPosition']=.48
        if finish in ['stem','stem-red']:p['labelPosition']=.60;p['labelHeight']=49
        if form in ['tall','slender-round','can','waisted','wave']:p['labelPosition']=.39;p['labelHeight']=68
        if form=='drop':p['labelPosition']=.56;p['labelWidth']=51;p['labelHeight']=44
        if form=='sail':p['labelPosition']=.63;p['labelWidth']=64;p['labelHeight']=42
        if form=='cone':p['labelPosition']=.69;p['labelWidth']=55;p['labelHeight']=40
        if cap=='integrated' and form not in ['can','capsule','round']:p['capHeight']=0
        if record['brand']=='Stéphane Humbert Lucas':p['labelBrand']='STÉPHANE HUMBERT LUCAS 777'
        if record['brand']=='Dame Perfumery Scottsdale':p['labelBrand']='DAME PERFUMERY'
        if record['brand']=='Duftanker MGO Duftmanufaktur':p['labelBrand']='MGO DUFTANKER'
        if record['brand']=='Milton-Lloyd / Jean Yves Cosmetics':p['labelBrand']='MILTON-LLOYD'
        if record['brand']=='Nicolaï / Parfums de Nicolaï':p['labelBrand']='NICOLAÏ'
        new.append(p)
    profiles=previous+new
    assert len(profiles)==312 and len({p['id'] for p in profiles})==312
    assert all(p['top']+p['height']<=205 for p in new)
    assert all(p['top']-p['capHeight']-9>=0 for p in new)
    (HERE/'catalog-data.js').write_text('export const BOTTLES = '+json.dumps(profiles,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    original=(SOURCE/'bottle-model.js').read_text(encoding='utf-8-sig')
    if "import { libraryModel }" not in original:
        original="import { libraryModel } from './library-model.js';\n"+original
        original=original.replace('export function model(perfume) {','export function model(perfume) {\n  if (perfume.renderer === "library-v1") return libraryModel(perfume,{element,prism,cylinder,ellipse});')
    (HERE/'bottle-model.js').write_text(original,encoding='utf-8')
    css=(SOURCE/'bottle-model.css').read_text(encoding='utf-8-sig')
    if "@import url('./library-model.css');" not in css:css="@import url('./library-model.css');\n"+css
    (HERE/'bottle-model.css').write_text(css,encoding='utf-8')
    print('Built 200 new profiles; total 312. Existing 112 retained unchanged.')

if __name__=='__main__': build()
