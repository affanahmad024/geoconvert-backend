from pyproj import Transformer, CRS
from typing import List, Dict, Any

def transform_coordinates(
    data: List[Dict[str, Any]],
    x_col: str,
    y_col: str,
    source_crs: str,
    target_crs: str
) -> List[Dict[str, Any]]:
    
    try:
        transformer = Transformer.from_crs(
            f"EPSG:{source_crs}", 
            f"EPSG:{target_crs}", 
            always_xy=True
        )
    except Exception as e:
        raise ValueError(f"Invalid CRS: {e}")

    results = []
    
    # Batch processing could be optimized with numpy/pandas vectorization
    # But for simplicity and list of dicts, we iterate.
    # If using pandas dataframe, we'd do it differently in the calling service.
    
    for row in data:
        try:
            x = float(row.get(x_col))
            y = float(row.get(y_col))
            
            out_x, out_y = transformer.transform(x, y)
            
            new_row = row.copy()
            new_row[f"{target_crs}_X"] = out_x
            new_row[f"{target_crs}_Y"] = out_y
            results.append(new_row)
        except (ValueError, TypeError):
            # Handle invalid data (NaN, non-numeric)
            err_row = row.copy()
            err_row["error"] = "Invalid coordinate values"
            results.append(err_row)
    
    return results
