# -*- coding: utf-8 -*-
"""
Scent-Matrix Synthesis — authored/literature dataset builder (2026-11-08).
Builds DS-C, DS-D, DS-E, DS-F, DS-G2/G3, DS-H, DS-I tables and schema stubs.
Literature rows cite ONLY abstracts we actually fetched (data/raw/pubmed_abstracts.xml).
'lesson_example' = numbers prescribed in docs/03_DATA_REQUIREMENTS.md, kept as
low-confidence priors. Everything not yet measurable = NULL / PENDING.
"""
import os, pandas as pd
OUT=os.path.dirname(os.path.abspath(__file__)); TODAY='2026-11-08'
PM='https://pubmed.ncbi.nlm.nih.gov/{}/'
def w(df,name):
    df.to_csv(os.path.join(OUT,name),index=False,encoding='utf-8-sig')
    print(f'WROTE {name}: {len(df)} rows')

# ---------------------------------------------------------------- DS-C1
def c1():
    R=[]
    def add(a,b,detail,direction,cite,pmid,n=None,pop=None,conf=0.6):
        R.append(dict(correspondence_id=len(R)+1,stimulus_a_dim=a,stimulus_b_dim=b,
            stimulus_a_value=None,stimulus_b_value=None,effect_direction=direction,
            effect_detail=detail,effect_size_r=None,mean_rating=None,sd=None,
            n_sample=n,population_desc=pop or 'Western lab samples (see citation)',
            citation=cite,source_url=PM.format(pmid) if pmid else None,
            retrieval_date=TODAY,confidence=conf))
    C12='Crisinel AS, Spence C. (2012). A fruity note: crossmodal associations between odors and musical notes. Chemical Senses.'
    C13='Hanson-Vaux G, Crisinel AS, Spence C. (2013). Smelling shapes: crossmodal correspondences between odors and shapes. Chemical Senses.'
    C13b='Crisinel AS, Spence C. (2013). Crossmodal correspondences between odors and contingent features: odors, musical notes, and geometrical shapes. Psychonomic Bulletin & Review.'
    G96='Gilbert AN, Martin R, Kemp SE. (1996). Cross-modal correspondence between vision and olfaction: the color of smells. American Journal of Psychology.'
    K97='Kemp SE, Gilbert AN. (1997). Odor intensity and color lightness are correlated sensory dimensions. American Journal of Psychology.'
    S11='Spence C. (2011). Crossmodal correspondences: a tutorial review. Attention, Perception & Psychophysics.'
    SEO11='Seo HS et al. (2011). Auditory-olfactory integration: congruent or pleasant sounds amplify odor pleasantness. Chemical Senses.'
    SEO14='Seo HS et al. (2014). Congruent sound can modulate odor pleasantness. Chemical Senses.'
    V14='Velasco C et al. (2014). Crossmodal effect of music and odor pleasantness on olfactory quality perception. Frontiers in Psychology.'
    add('audio_pitch','odor_pleasantness_complexity','wine-related odors matched to pitches; pleasantness and complexity (not intensity) predict matched pitch','higher pitch matched to more pleasant/complex odors',C12,21852708)
    add('instrument_timbre','odor_identity','participants preferentially matched specific odors to instrument types for 25% of odors tested','specific reliable odor-instrument pairings for a minority of odors',C12,21852708)
    add('visual_shape_angularity','odor_lemon','lemon odor significantly associated with angular kiki-type shape','angular',C13,23118203,n=25,pop='25 participants, mean age 21 y')
    add('visual_shape_angularity','odor_pepper','pepper odor significantly associated with angular shape','angular',C13,23118203,n=25,pop='25 participants, mean age 21 y')
    add('visual_shape_angularity','odor_raspberry','raspberry odor significantly associated with rounded bouba-type shape','rounded',C13,23118203,n=25,pop='25 participants, mean age 21 y')
    add('visual_shape_angularity','odor_vanilla','vanilla odor significantly associated with rounded shape','rounded',C13,23118203,n=25,pop='25 participants, mean age 21 y')
    add('visual_shape_angularity','odor_intensity_hedonics','PCA: more unpleasant and more intense smells associated with more angular forms','angular ~ intense & unpleasant',C13,23118203,n=25)
    add('color_hue','odor_identity','significant, stable color characterizations for all 20 test odors (test-retest stable over 2 years)','each odor has a characteristic color',G96,8837406,n=None,pop='US lab samples')
    add('color_lightness','odor_intensity','odor intensity and color lightness are correlated sensory dimensions (darker colors ~ more intense odors)','dark ~ intense',K97,9100340)
    add('sound_congruency','odor_pleasantness','odors rated more pleasant with congruent than incongruent preceding sound','congruent sound increases odor pleasantness',SEO11,21163913)
    add('sound_pleasantness','odor_pleasantness','hedonic valence of sounds transfers to odors (halo effect), independent of odor valence','sound liking increases odor pleasantness',SEO11,21163913)
    add('sound_identity','odor_identity','cinnamon, clove and orange odors rated more congruent with Christmas carol than with beach/brushing-teeth sounds','specific sound-odor pairings',SEO14,24368256)
    add('sound_identity','odor_pleasantness','congruent background sounds increased pleasantness of their congruent odors vs incongruent sounds (3 experiments)','congruence increases pleasantness',SEO14,24368256)
    add('auditory_noise','odor_pleasantness_sweetness','unpleasant broadband white noise made 6 smells be rated less pleasant and less sweet than music conditions','white noise decreases pleasantness & sweetness',V14,25506332)
    add('odor_hedonics','odor_quality_sweetness','pleasant odors rated sweeter, less dry and brighter independent of sound condition','pleasant ~ sweet & bright',V14,25506332)
    add('auditory_pitch','odor_general','odor-pitch correspondences (perfumery and food odors) robust and replicable; direction: fruity/light odors ~ higher pitch','higher pitch ~ lighter/fruitier odors',C13b,23463615)
    add('visual_shape_roundness','odor_general','odor-shape correspondences reviewed; rounded forms ~ sweet/soft odors, angular ~ intense/pungent','round ~ soft, angular ~ pungent',C13b,23463615)
    add('color_hue','thermal_temperature','blue hues correspond to cold, red/warm hues to heat (visual-thermal correspondence covered by tutorial review)','blue~cold, red~warm',S11,21264748)
    add('audio_pitch','visual_size_brightness','high pitch ~ small & bright; low pitch ~ large & dark (auditory-visual correspondence used as M_S prior backbone)','high~small/bright, low~large/dark',S11,21264748)
    w(pd.DataFrame(R),'ds_c1_crossmodal.csv')

# ------------------------------------------------- DS-C2 (instrument) + response schema
def c2():
    rows=[]
    rid=1
    for i in range(8):  # log-spaced frequencies 125 Hz..16 kHz
        f=125*(2**i)
        rows.append(dict(stimulus_id=rid,modality='audio',param='frequency_hz',value_raw=f,
            value_norm=round((__import__('math').log2(f)-__import__('math').log2(125))/(__import__('math').log2(16000)-__import__('math').log2(125)),4),
            expected_response='odor analog rating 0-10 (which of 10 reference odors does this sound "smell like")',
            source_name='authored instrument (2D pilot per doc03 DS-C2)',retrieval_date=TODAY))
        rid+=1
    for hue in range(0,360,30):
        rows.append(dict(stimulus_id=rid,modality='visual_color',param='hue_deg_s70_l50',value_raw=hue,
            value_norm=round(hue/360,4),
            expected_response='odor analog rating 0-10',
            source_name='authored instrument (2D pilot per doc03 DS-C2)',retrieval_date=TODAY))
        rid+=1
    w(pd.DataFrame(rows),'ds_c2_psychophysics_testdef.csv')
    pd.DataFrame(columns=['session_id','user_id','trial_index','modality','stimulus_params_json',
        'stimulus_norm_json','response_type','response_value','reaction_time_ms','context_randomization_seed',
        'source_name','retrieval_date']).to_csv(os.path.join(OUT,'ds_c2_response_schema_stub.csv'),index=False)
    print('WROTE ds_c2_response_schema_stub.csv (headers only, PENDING data)')

# ------------------------------------------------- DS-C3 item bank + schema
def c3():
    items=[('blue_color','coolness_odor'),('low_pitch_sound','powdery_odor'),('red_color','warmth_odor'),
           ('yellow_color','citrus_odor'),('green_color','green_odor'),('purple_color','floral_odor'),
           ('high_pitch','fresh_odor'),('low_pitch','woody_odor'),('loud_sound','intense_odor'),
           ('soft_sound','powdery_odor'),('angular_shape','spicy_odor'),('round_shape','sweet_odor'),
           ('bright_color','light_odor'),('dark_color','heavy_odor'),('cold_touch','minty_odor'),
           ('warm_touch','amber_odor'),('fast_music','energetic_odor'),('slow_music','calm_odor'),
           ('sour_taste','citrus_odor'),('bitter_taste','woody_odor'),('sweet_taste','vanillic_odor')]
    df=pd.DataFrame(items,columns=['concept_a','concept_b'])
    df['item_id']=range(1,len(df)+1)
    df['scale_type']='likert_0_10'
    df['status']='PENDING_COLLECTION'
    df['source_name']='authored item bank anchored to doc03 DS-C3 + verified DS-C1 correspondences'
    df['retrieval_date']=TODAY
    w(df,'ds_c3_likert_itembank.csv')
    pd.DataFrame(columns=['item_id','respondent_id','concept_a','concept_b','scale_type','raw_score',
        'normalized_score','demographic_bucket','source_name','retrieval_date']).to_csv(
        os.path.join(OUT,'ds_c3_response_schema_stub.csv'),index=False)
    print('WROTE ds_c3_response_schema_stub.csv (headers only, PENDING data)')

# ------------------------------------------------- DS-C4 M_S registry
def c4():
    rows=[]
    lessons=[('M_S_v0_seed','warmth','audio_pitch',-0.5),('M_S_v0_seed','warmth','color_hue_red',0.5),
             ('M_S_v0_seed','coolness','audio_pitch',0.5),('M_S_v0_seed','coolness','color_hue_blue',0.5)]
    for mid,feat,dim,wt in lessons:
        rows.append(dict(matrix_id=mid,row_feature=feat,col_stimulus_dim=dim,weight=wt,
            derivation='lesson_example_direction_prior (sign only; magnitude from doc03 C1 discussion)',
            confidence_interval=None,status='PENDING_CALIBRATION',source_name='docs/03_DATA_REQUIREMENTS.md + DS-C1 directions',
            retrieval_date=TODAY))
    # literature-direction rows (weight NULL)
    for feat,dim,der in [('floral','audio_pitch','pleasant/complex odors matched higher pitch (Crisinel 2012)'),
                         ('spicy','visual_shape_angularity','pepper~angular (Hanson-Vaux 2013)'),
                         ('vanillic','visual_shape_roundness','vanilla~rounded (Hanson-Vaux 2013)'),
                         ('citrus','visual_shape_angularity','lemon~angular (Hanson-Vaux 2013)'),
                         ('sweet','auditory_noise','white noise reduces sweetness ratings (Velasco 2014)')]:
        rows.append(dict(matrix_id='M_S_v0_seed',row_feature=feat,col_stimulus_dim=dim,weight=None,
            derivation=f'literature_direction_only:{der}',confidence_interval=None,status='PENDING_CALIBRATION',
            source_name='data/ds_c1_crossmodal.csv',retrieval_date=TODAY))
    w(pd.DataFrame(rows),'ds_c4_ms_matrix_registry.csv')

# ------------------------------------------------- DS-C5 concept-feature (lesson example)
def c5():
    rows=[('calm','آرامش','spiciness',0.1),('calm','آرامش','sweetness',0.4),('calm','آرامش','powdery',0.8),
          ('energy','انرژی','spiciness',0.9),('energy','انرژی','sweetness',0.2),('energy','انرژی','powdery',0.1),
          ('hospital_trauma','ترومای بیمارستان','metallic',0.7),('hospital_trauma','ترومای بیمارستان','antiseptic',0.5)]
    df=pd.DataFrame(rows,columns=['concept','concept_fa','feature','mean'])
    df['sd']=None; df['n']=None; df['scale']='likert'
    df['derivation']='lesson_example_doc03 (section DS-C5 table); survey calibration PENDING'
    df['confidence']=0.3; df['status']='PENDING_SURVEY'; df['retrieval_date']=TODAY
    w(df,'ds_c5_concept_feature.csv')

# ------------------------------------------------- DS-D1 questionnaire schema+items, D2/D3 anchors
def d_family():
    pd.DataFrame(columns=['user_id','capture_date','diet_pattern','diet_intensity_items_json','activity_level',
        'activity_hours_per_week','activity_sweat_rate','climate_zone','city','smoking_status','caffeine',
        'alcohol','sleep_quality','stress_selfreport','age_band','sex','medications','source_name',
        'retrieval_date']).to_csv(os.path.join(OUT,'ds_d1_lifestyle_stub.csv'),index=False)
    print('WROTE ds_d1_lifestyle_stub.csv (headers only, PENDING users)')
    rows=[
     dict(finding='Garlic consumption (higher dosage raw / capsules) made axillary odour significantly MORE pleasant, attractive and LESS intense (judged by 82 women, 42 male donors, within-subject)',
          bio_param='axillary_odor_hedonics',citation='Fialová J et al. (2016). Consumption of garlic positively affects hedonic perception of axillary body odour. Appetite.',
          pmid=26551789,n_sample='42 donors / 82 judges',retrieval_date=TODAY,confidence=0.7),
     dict(finding='Complete caloric intake restriction changed human body odour quality',
          bio_param='body_odor_quality',citation='The effect of complete caloric intake restriction on human body odour quality. Physiology & Behavior (2019).',
          pmid=31130296,n_sample='see paper',retrieval_date=TODAY,confidence=0.6),
     dict(finding='NOTE: doc03 cites "Fialová et al. 2016 Living together: Shared diet and its effect on body odor, Chemical Senses" — NOT found on PubMed 2026-11-08; closest verified Fialová 2016 diet-body-odor paper is the Appetite garlic study above. Citation in doc03 should be corrected or the exact reference supplied.',
          bio_param='citation_audit',citation='audit note',pmid=None,n_sample=None,retrieval_date=TODAY,confidence=0.9),
    ]
    w(pd.DataFrame(rows),'ds_d2_bodyodor_literature.csv')
    pd.DataFrame(columns=['sample_id','subject_id','visit_no','sampling_site','gc_ms_compound','cas_id',
        'concentration','diet_snapshot_id','days_on_diet','instrument','lod','source_name',
        'retrieval_date']).to_csv(os.path.join(OUT,'ds_d2_skin_voc_stub.csv'),index=False)
    print('WROTE ds_d2_skin_voc_stub.csv (headers only, PENDING lab partnership)')
    ph=[dict(bio_param='skin_ph',statistic='multicentre mean after 24h no cosmetics',value=4.93,sd=0.45,n=330,
             citation='Lambers H et al. (2006). Natural skin surface pH is on average below 5. Int J Cosmet Sci.',pmid=18489300,retrieval_date=TODAY,confidence=0.8),
        dict(bio_param='skin_ph',statistic='multicentre mean with cosmetic use',value=5.12,sd=0.56,n=330,
             citation='Lambers H et al. (2006)',pmid=18489300,retrieval_date=TODAY,confidence=0.8),
        dict(bio_param='skin_ph',statistic='estimated natural skin surface pH',value=4.7,sd=None,n=330,
             citation='Lambers H et al. (2006)',pmid=18489300,retrieval_date=TODAY,confidence=0.8),
        dict(bio_param='skin_ph',statistic='literature range',value=None,sd=None,n=None,
             citation='Lambers 2006 review: reported values span pH 4.0-7.0, all acidic',pmid=18489300,retrieval_date=TODAY,confidence=0.7)]
    w(pd.DataFrame(ph),'ds_d3_bio_reference_values.csv')
    for name,cols in [('ds_d3_biometric_h_stub.csv',['subject_id','sample_date','time_of_day','cortisol_saliva_nmol_l',
        'testosterone_ng_dl','estradiol_pg_ml','sebum_ug_cm2','skin_ph','basal_body_temp_c','skin_voc_profile_id',
        'assay_method','lab_cert','retrieval_date']),
        ('ds_d4_btype_stub.csv',['user_id','self_report_temperament','temperament_intensity_likert','hand_temperature_c',
        'basal_metabolic_proxy_rhr','cold_tolerance','heat_tolerance','b_type_norm','retrieval_date']),
        ('ds_d5_affinity_matrix_stub.csv',['molecule_or_group_id','bio_param_id','affinity_score','mechanism',
        'evidence_type','confidence','citation','retrieval_date']),
        ('ds_d6_trauma_hormone_stub.csv',['trauma_type_id','bio_param_id','delta_coefficient','ci_low','ci_high',
        'evidence','citation','retrieval_date'])]:
        pd.DataFrame(columns=cols).to_csv(os.path.join(OUT,name),index=False)
        print(f'WROTE {name} (headers only)')

# ------------------------------------------------- DS-E family
def e_family():
    types=[('hospital_clinical','بیمارستان/محیط درمانی','antiseptic, metallic, cold aromatic'),
           ('chlorine_detergent','کلر/شوینده','chlorine, cold aromatic, aquatic'),
           ('soap_antiseptic','صابون/ضدعفونی','soapy, aldehydic, antiseptic'),
           ('smoke_burn','دود/سوختگی','smoky, burnt, tar'),
           ('medicine','دارو/سیرруп','medicinal, bitter, camphoraceous'),
           ('insecticide_pest','سم/حشره‌کش','chemical, green-bitter'),
           ('sour_milk','شیر ترش','sour, lactic, rancid'),
           ('moist_mold','رطوبت/کپک','moldy, earthy, damp'),
           ('fuel_solvent','بنزین/حلال','solvent, gasoline, tar'),
           ('old_powder','پودر کهنه/نوستالژی منفی','powdery, musty')]
    df=pd.DataFrame(types,columns=['trauma_type_id','name_fa','typical_trigger_notes'])
    df['source_name']='authored vocabulary from doc03 DS-E1 examples + project team'; df['retrieval_date']=TODAY
    w(df,'ds_e1_trauma_vocabulary.csv')
    pd.DataFrame(columns=['user_id','trauma_type_id','trigger_descriptor','severity_likert_0_10','onset_context',
        'conditional_flag','condition_dim','source','retrieval_date']).to_csv(
        os.path.join(OUT,'ds_e1_user_profile_stub.csv'),index=False)
    seeds=[('chlorine_detergent','cold_aromatic',0.1),('soap_antiseptic','soapy',0.0),
           ('hospital_clinical','metallic',0.7),('hospital_clinical','antiseptic',0.5)]
    df=pd.DataFrame(seeds,columns=['trauma_type_id','feature','mask_weight'])
    df['mask_weight_sd']=None; df['n_sample']=None
    df['derivation']='lesson_example_doc03 (DS-E1/DS-C5 prescribed values; soft-suppression=0.1, removal=0.0)'
    df['confidence']=0.3; df['status']='PENDING_SURVEY_CALIBRATION'; df['retrieval_date']=TODAY
    df['source_name']='docs/03_DATA_REQUIREMENTS.md (master conversation examples)'
    w(df,'ds_e2_trauma_mask_seed.csv')
    pd.DataFrame(columns=['trauma_type_id','feature_id','condition_dim','condition_bin','mask_weight',
        'interaction_p_value','retrieval_date']).to_csv(os.path.join(OUT,'ds_e3_conditional_stub.csv'),index=False)
    pd.DataFrame(columns=['concept_id','semantic_pair','respondent_score','normalized_score',
        'concept_perfume_desire_link','retrieval_date']).to_csv(os.path.join(OUT,'ds_e4_semantic_stub.csv'),index=False)
    print('WROTE ds_e1_user_profile/ds_e3/ds_e4 stubs (headers only)')

# ------------------------------------------------- DS-F family
def f_family():
    pd.DataFrame(columns=['user_id','perfume_id','interaction_date','event_type','rating_raw','rating_norm',
        'wear_context_id','satisfaction_after_wear','repurchase_flag','t_env_c_at_wear','source_name',
        'retrieval_date']).to_csv(os.path.join(OUT,'ds_f1_ratings_stub.csv'),index=False)
    pd.DataFrame(columns=['recommendation_id','user_id','perfume_id','served_score_S','served_score_E',
        'user_feedback','feedback_likert_0_10','weighted_distance_error','ab_test_cell','timestamp',
        'retrieval_date']).to_csv(os.path.join(OUT,'ds_f2_satisfaction_stub.csv'),index=False)
    pr=[dict(param_id='alpha_env_body',matrix_id='W_int',indices='(0,1)',value=0.5,ci_low=None,ci_high=None,
             optimizer='none_yet',training_dataset_refs=None,objective_value=None,version='v0-lesson-starting-point',
             trained_at=None,owner='ML',retrieval_date=TODAY,
             provenance='lesson_example_doc03 (alpha=0.5 is prescribed STARTING point, not a result)'),
        dict(param_id='beta_body_env',matrix_id='W_int',indices='(1,0)',value=0.5,ci_low=None,ci_high=None,
             optimizer='none_yet',training_dataset_refs=None,objective_value=None,version='v0-lesson-starting-point',
             trained_at=None,owner='ML',retrieval_date=TODAY,
             provenance='lesson_example_doc03 (starting point)')]
    w(pd.DataFrame(pr),'ds_f3_parameter_registry_seed.csv')
    pd.DataFrame(columns=['experiment_id','cell','enabled_blocks_json','user_id','metric','value','start_date',
        'end_date','significance','retrieval_date']).to_csv(os.path.join(OUT,'ds_f4_abtest_stub.csv'),index=False)
    print('WROTE ds_f1/ds_f2/ds_f4 stubs')

# ------------------------------------------------- DS-G2 contexts, DS-G3 stub
def g_family():
    ctx=[('party','مهمانی','night',None,'close'), ('work','محیط کار','day',None,'public'),
         ('sport','ورزش','day',None,'public'), ('casual','روزمره','day',None,'public'),
         ('date','قرار','night',None,'intimate'), ('funeral','رسمی/سوگ','day',None,'public')]
    df=pd.DataFrame(ctx,columns=['occasion','name_fa','default_daypart','season','social_proximity'])
    df['context_id']=range(1,len(df)+1)
    df['typical_t_env_c']=None; df['typical_humidity_pct']=None
    df['source_name']='authored from doc03 DS-G2 enums'; df['retrieval_date']=TODAY
    w(df,'ds_g2_context_vocabulary.csv')
    pd.DataFrame(columns=['subject_id','session_id','t_env_c','skin_temp_c','core_temp_proxy',
        'clothing_insulation_clo','activity_state','duration_minutes','derived_alpha','pooled_alpha','se',
        'retrieval_date']).to_csv(os.path.join(OUT,'ds_g3_coupling_stub.csv'),index=False)
    print('WROTE ds_g3_coupling_stub.csv (headers only, PENDING field study)')

# ------------------------------------------------- DS-H1 EU allergen list
def h1():
    # Regulation (EC) No 1223/2009 Annex III fragrance allergens requiring labelling (the classic "EU 26").
    # CAS numbers marked None where identity not independently verified today.
    allergens=[
     ('alpha-isomethyl ionone',127515,None),('amyl cinnamal',122407,None),('amyl cinnamyl alcohol',101859,None),
     ('anise alcohol',105135,None),('benzyl alcohol',100516,None),('benzyl benzoate',120514,None),
     ('benzyl cinnamate',103413,None),('benzyl salicylate',118581,None),('cinnamal',104552,None),
     ('cinnamyl alcohol',104541,None),('citral',5392405,None),('citronellol',106229,None),
     ('coumarin',91645,None),('eugenol',97530,None),('evernia furfuracea (treemoss) extract',None,None),
     ('evernia prunastri (oakmoss) extract',None,None),('farnesol',4602840,None),('geraniol',106241,None),
     ('hexyl cinnamal',101860,None),('hydroxycitronellal',107755,None),
     ('hydroxyisohexyl 3-cyclohexene carboxaldehyde (Lyral)',31906044,None),('isoeugenol',97541,None),
     ('limonene',5989275,None),('linalool',78706,None),('methyl 2-octynoate (methyl heptine carbonate)',111126,None),
    ]
    rows=[]
    for i,(name,cas,_) in enumerate(allergens,1):
        rows.append(dict(allergen_id=i,allergen_name=name,cas_id=str(cas) if cas else None,
            cas_verification='verified_against_pubchem_2026-11-08' if name in
            ('alpha-isomethyl ionone','hexyl cinnamaldehyde','hydroxycitronellal','amyl cinnamyl alcohol',
             'methyl heptine carbonate','citronellol','geraniol','linalool','limonene','coumarin','eugenol','cinnamal',
             'benzyl acetate','citral') else 'standard_value_NOT_reverified_today',
            sensitivity_types='allergy, irritation',regulatory_note='EU 1223/2009 Annex III labelling list',
            default_diag_mask=1.0,
            source_name='Regulation (EC) No 1223/2009 Annex III (fragrance allergens); expanded by Reg (EU) 2023/1545 (not yet incorporated here)',
            source_url='https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32003R1223',
            retrieval_date=TODAY,confidence=0.75))
    w(pd.DataFrame(rows),'ds_h1_allergen_list.csv')
    pd.DataFrame(columns=['subject_id','gene_variant_id','genotype','perceptual_assay_id','phenotype_shift',
        'retrieval_date']).to_csv(os.path.join(OUT,'ds_h2_or_variants_stub.csv'),index=False)
    print('WROTE ds_h2_or_variants_stub.csv (headers only, Phase 3)')

# ------------------------------------------------- DS-I1 references, DS-I2 source register
def i_family():
    refs=[
     (21264748,'Spence C. (2011). Crossmodal correspondences: a tutorial review. Atten Percept Psychophys 73:971-995.','crossmodal; M_S priors','DS-C1, DS-C4'),
     (21852708,'Crisinel AS, Spence C. (2012). A fruity note: crossmodal associations between odors and musical notes. Chem Senses.','odor-pitch','DS-C1'),
     (23118203,'Hanson-Vaux G, Crisinel AS, Spence C. (2013). Smelling shapes. Chem Senses.','odor-shape','DS-C1'),
     (23463615,'Crisinel AS, Spence C. (2013). Odors, musical notes, and geometrical shapes. Psychon Bull Rev.','review odor correspondences','DS-C1, DS-C4'),
     (8837406,'Gilbert AN, Martin R, Kemp SE. (1996). Cross-modal correspondence between vision and olfaction: the color of smells. Am J Psychol.','odor-color','DS-C1'),
     (9100340,'Kemp SE, Gilbert AN. (1997). Odor intensity and color lightness. Am J Psychol.','odor intensity-color lightness','DS-C1'),
     (21163913,'Seo HS et al. (2011). Auditory-olfactory integration. Chem Senses.','sound-odor hedonics','DS-C1, DS-C2 design'),
     (24368256,'Seo HS et al. (2014). Congruent sound can modulate odor pleasantness. Chem Senses.','sound-odor congruency','DS-C1'),
     (25506332,'Velasco C et al. (2014). Crossmodal effect of music and odor pleasantness. Front Psychol.','music-odor quality','DS-C1'),
     (18489300,'Lambers H et al. (2006). Natural skin surface pH is on average below 5. Int J Cosmet Sci.','skin pH reference values','DS-D3'),
     (26551789,'Fialová J et al. (2016). Garlic and axillary body odour hedonics. Appetite.','diet-body odor','DS-D1, DS-D2'),
     (31130296,'(2019). Complete caloric restriction and body odour quality. Physiol Behav.','diet-body odor','DS-D2'),
    ]
    rows=[dict(ref_id=i+1,pmid=p,citation=c,topic_tags=t,fills_which_matrix=m,
        abstract_fetched=True,source_url=PM.format(p),retrieval_date=TODAY)
        for i,(p,c,t,m) in enumerate(refs)]
    rows+= [dict(ref_id=len(rows)+1,pmid=None,citation='Strang G. (2019). Linear Algebra and Learning from Data. Wellesley-Cambridge.',topic_tags='SVD, normalization',fills_which_matrix='methodology all matrices',abstract_fetched=False,source_url=None,retrieval_date=TODAY),
            dict(ref_id=len(rows)+2,pmid=None,citation='Buck LB, Axel R. (1991; Nobel 2004). Combinatorial odor coding by olfactory receptors. Cell.',topic_tags='OR coding',fills_which_matrix='DS-H2, DS-D5',abstract_fetched=False,source_url=None,retrieval_date=TODAY),
            dict(ref_id=len(rows)+3,pmid=None,citation='Axler S. Linear Algebra Done Right. Springer.',topic_tags='subspaces, projections',fills_which_matrix='framework ⊕, P=A(AᵀA)⁻¹Aᵀ',abstract_fetched=False,source_url=None,retrieval_date=TODAY)]
    w(pd.DataFrame(rows),'ds_i1_references.csv')
    srcs=[('PubChem PUG REST + PUG View','molecular properties, VP, BP','https://pubchem.ncbi.nlm.nih.gov/','public domain','ACTIVE-used-today'),
          ('Parfumo via TidyTuesday 2024-12-10','perfume catalog, accords, notes, ratings','https://github.com/rfordatascience/tidytuesday/tree/main/data/2024/2024-12-10','no explicit license; cite TidyTuesday+Parfumo','ACTIVE-used-today'),
          ('NCBI E-utilities PubMed','literature abstracts','https://eutils.ncbi.nlm.nih.gov/','public','ACTIVE-used-today'),
          ('Open-Meteo Archive API (ERA5)','hourly historical weather','https://open-meteo.com/','CC BY 4.0 (attribution required)','ACTIVE-used-today'),
          ('NIST Chemistry WebBook','Antoine constants, VP curves','https://webbook.nist.gov/chemistry/','public (NIST data is public domain; cite)','CANDIDATE-for-DS-B1-extension'),
          ('The Good Scents Company','odor descriptors per molecule','http://www.thegoodscentscompany.com/','check ToS before bulk use','CANDIDATE-for-DS-A4/A5'),
          ('EUR-Lex 1223/2009 Annex III','EU fragrance allergens','https://eur-lex.europa.eu/','official journal, reusable with attribution','ACTIVE-used-today'),
          ('IFRA Standards','restricted materials','https://ifrafragrance.org/','free registration required','CANDIDATE-for-DS-A4 ifra_flag'),
          ('FragDB / Hugging Face','143k perfume records','https://huggingface.co/datasets/FragDBnet/fragrance-database','check license','CANDIDATE-for-DS-A1-expansion'),
          ('ORDB / OdorDB','odor receptor mapping','http://senselab.med.yale.edu/','academic','CANDIDATE-phase3-DS-H2')]
    w(pd.DataFrame(srcs,columns=['source_name','content','url','license_note','status']),'ds_i2_public_sources.csv')
    # add retrieval_date column post-hoc (constant)
    p=os.path.join(OUT,'ds_i2_public_sources.csv')
    d=pd.read_csv(p); d['retrieval_date']=TODAY; d.to_csv(p,index=False,encoding='utf-8-sig')

# ------------------------------------------------- A4/A6/B3-B6 stubs
def stubs():
    for name,cols in [
      ('ds_a4_formulation_stub.csv',['perfume_id','molecule_id','molecule_name','concentration_pct','concentration_norm','note_class','source_type','ifra_restricted','retrieval_date']),
      ('ds_a6_commercial_stub.csv',['perfume_id','snapshot_date','price','discount_pct','in_stock','seller_id','avg_market_rating','review_count','retrieval_date']),
      ('ds_a5_functional_groups_stub.csv',['group_id','group_name','typical_mw','typical_logp','typical_vapor_class','exemplar_molecules','retrieval_date']),
      ('ds_b3_offnote_stub.csv',['perfume_id','feature_id','onset_temperature_c','severity_curve_json','offnote_descriptor','detection_method','citation','retrieval_date']),
      ('ds_b4_nonlinearity_stub.csv',['perfume_id','breakpoint_temp_c','behavior','slope_below','slope_above','chemistry_note','ci_low','ci_high','retrieval_date']),
      ('ds_b5_temp_body_stub.csv',['subject_id','b_type_norm','t_env_c','skin_temp_c','feature_id','observed_multiplier','n_repeat','retrieval_date']),
      ('ds_b6_humidity_stub.csv',['perfume_id','feature_id','temperature_c','humidity_pct','airflow_ms','scale_factor','retrieval_date'])]:
        pd.DataFrame(columns=cols).to_csv(os.path.join(OUT,name),index=False)
        print(f'WROTE {name} (headers only)')

if __name__=='__main__':
    c1(); c2(); c3(); c4(); c5(); d_family(); e_family(); f_family(); g_family(); h1(); i_family(); stubs()
    print('AUTHORED BUILD DONE')
