import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route,BATCH_27DEC_FIXED
for marker,(families,sid,needed) in BATCH_27DEC_FIXED.items():
    for family in families:
        a=route(family,needed)
        assert a['route']=='reference' and a['profile_reference']==f'examples/hlr-{sid}/profile.md' and not a['release_allowed']
        for k in needed-{marker}:
            b=route(family,needed-{k})
            assert b['route']=='manual' and b['missing_required_features']==[k]
        c=route(family,needed|{'unverified_extra_feature'})
        assert c['route']=='manual' and c['unhandled_features']==['unverified_extra_feature']
print(f'{len(BATCH_27DEC_FIXED)} fixed routes with individual missing and added-feature rejection passed')
