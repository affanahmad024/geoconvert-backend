from pyproj.database import query_crs_info
from pyproj.enums import PJType

print('pyproj', __import__('pyproj').__version__)
for pj_type in [PJType.PROJECTED_CRS, PJType.GEOGRAPHIC_2D_CRS]:
    results = list(query_crs_info(auth_name='EPSG', pj_types=[pj_type]))
    print('pj_type', pj_type, 'count', len(results))
    if not results:
        continue
    r = results[0]
    print('code:', repr(r.code), type(r.code))
    print('name:', repr(r.name), type(r.name))
    print('auth_name:', getattr(r, 'auth_name', None))
    print('type_', getattr(r, 'type_', None), type(getattr(r, 'type_', None)))
    break
