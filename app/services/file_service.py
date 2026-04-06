import io
import pandas as pd
from pyproj import Transformer


def process_file(
    file_bytes: bytes,
    filename: str,
    x_col: str,
    y_col: str,
    source_crs: str,
    target_crs: str,
) -> pd.DataFrame:
    buf = io.BytesIO(file_bytes)

    if filename.endswith('.csv'):
        df = pd.read_csv(buf)
    elif filename.endswith(('.xls', '.xlsx')):
        df = pd.read_excel(buf)
    else:
        raise ValueError("Unsupported file format")

    if x_col not in df.columns or y_col not in df.columns:
        raise ValueError(f"Columns '{x_col}', '{y_col}' not found in file")

    transformer = Transformer.from_crs(
        f"EPSG:{source_crs}",
        f"EPSG:{target_crs}",
        always_xy=True,
    )

    # Vectorized — processes all rows at once via PROJ C library (~100x faster than row-by-row)
    out_x, out_y = transformer.transform(
        df[x_col].to_numpy(),
        df[y_col].to_numpy(),
    )

    df[f"{target_crs}_X"] = out_x
    df[f"{target_crs}_Y"] = out_y

    return df
