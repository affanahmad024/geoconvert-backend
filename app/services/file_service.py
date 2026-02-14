import pandas as pd
from typing import List, Dict, Any, Tuple
from app.services.transform_service import transform_coordinates

def process_file(
    file_path: str,
    x_col: str,
    y_col: str,
    source_crs: str,
    target_crs: str
) -> Tuple[pd.DataFrame, int, int]:
    
    # Detect format
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
    elif file_path.endswith(('.xls', '.xlsx')):
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Unsupported file format")

    if x_col not in df.columns or y_col not in df.columns:
        raise ValueError(f"Columns {x_col}, {y_col} not found in file")

    # We can use apply with pyproj transformer for efficiency
    from pyproj import Transformer
    transformer = Transformer.from_crs(
        f"EPSG:{source_crs}", 
        f"EPSG:{target_crs}", 
        always_xy=True
    )
    
    success_count = 0
    error_count = 0
    
    def transform_row(row):
        nonlocal success_count, error_count
        try:
            x = float(row[x_col])
            y = float(row[y_col])
            out_x, out_y = transformer.transform(x, y)
            success_count += 1
            return pd.Series([out_x, out_y])
        except Exception:
            error_count += 1
            return pd.Series([None, None])

    df[[f"{target_crs}_X", f"{target_crs}_Y"]] = df.apply(transform_row, axis=1)
    
    return df, success_count, error_count
