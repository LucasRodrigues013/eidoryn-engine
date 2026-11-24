"""EIDORYN 4.6 | geopolitical, geography and environment consistency layer."""
from __future__ import annotations
import copy
class AtlasError(ValueError):pass

def base_realms()->dict:
    return {'schema':'eidoryn/atlas/4.6', 'hierarchy':[
      {'id':'Ildara','kind':'continent','parent':None,'classification':'canon','source':'01_MUNDO_E_CANONE.md'},
      {'id':'Valemir','kind':'region','parent':'Ildara','classification':'canon','source':'01_MUNDO_E_CANONE.md'},
      {'id':'cidades_livres_orvald','name':'Cidades Livres de Orvald','kind':'jurisdiction','parent':'Valemir','classification':'canon','source':'cap001 rev001'},
      {'id':'Orvald','kind':'city','parent':'cidades_livres_orvald','classification':'canon','source':'cap001 rev001'}],
      'separate_political_authorities':['Coroa de Auren','Senhorios de Miravel'],
      'routes':[], 'environment_observations':[],
      'not_all_locations_have_distance_metrics':True}

def add_place_index(atlas:dict,places:list[dict])->dict:
    a=copy.deepcopy(atlas); ids={x['id'] for x in a['hierarchy']}
    for p in places:
        if p['id'] in ids:raise AtlasError('duplicate locale')
        # normalize the place hierarchy without rewriting the source registry
        if p['parent_id'] not in ('Orvald','Valemir'):
            raise AtlasError('unsupported parent in Orvald starting region')
        a['hierarchy'].append({'id':p['id'],'name':p['name'],'kind':'site',
          'parent':'Orvald','source':p['evidence']['source'],
          'classification':p['evidence']['class']})
        ids.add(p['id'])
    validate_atlas(a)
    return a

def validate_atlas(atlas:dict)->None:
    rows=atlas.get('hierarchy',[]); ids=[r.get('id') for r in rows]
    if len(ids)!=len(set(ids)):raise AtlasError('duplicate IDs')
    ref={r['id']:r for r in rows}
    for p in rows:
        if p['parent'] is not None and p['parent'] not in ref:raise AtlasError('dangling parent')
        cursor=p['id']; ancestors=set()
        while cursor is not None:
            if cursor in ancestors:raise AtlasError('cyclic hierarchy')
            ancestors.add(cursor);cursor=ref[cursor]['parent']
    if ref.get('Orvald',{}).get('parent')!='cidades_livres_orvald':
        raise AtlasError('Orvald cannot be reassigned to the Coroa de Auren')
    for route in atlas.get('routes',[]):
        if route.get('from') not in ref or route.get('to') not in ref:raise AtlasError('unknown route endpoint')
        if not route.get('source'):raise AtlasError('unattributed route')
        if route.get('time_minutes') is not None and not route.get('time_supported_by_source'):
            raise AtlasError('invented journey time')

def propose_route(atlas:dict,*,from_place:str,to_place:str,route_kind:str,source:str,
                  observed:bool=False,time_minutes:int|None=None,time_supported_by_source:bool=False)->dict:
    row={'from':from_place,'to':to_place,'type':route_kind,'source':source,
         'classification':'draft' if observed else 'proposal','time_minutes':time_minutes,
         'time_supported_by_source':time_supported_by_source,'not_necessarily_open_now':True}
    result=copy.deepcopy(atlas);result.setdefault('routes',[]).append(row);validate_atlas(result)
    return result

def scene_geography(atlas:dict,location_id:str,*,environment_date:str|None=None)->dict:
    validate_atlas(atlas); ref={r['id']:r for r in atlas['hierarchy']}
    if location_id not in ref:raise AtlasError('unknown place')
    path=[];it=location_id
    while it is not None:
        p=ref[it];path.append(p.get('name',p['id']));it=p['parent']
    env=[x for x in atlas.get('environment_observations',[]) if x.get('location_id')==location_id and (environment_date is None or x.get('date')==environment_date)]
    return {'hierarchy_near_to_far':path,'observed_environment':copy.deepcopy(env),
       'other_jurisdictions_not_equivalent':copy.deepcopy(atlas.get('separate_political_authorities',[])),
       'distance_unknown_without_source':True}
