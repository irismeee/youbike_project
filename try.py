import pandas as pd
import requests

# 下載 YouBike 即時資料（JSON 格式）
url = "https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json"
response = requests.get(url)
data = response.json()

# 轉成 DataFrame（表格）
df = pd.DataFrame(data)

# 看一下資料長什麼樣
print(df.head())
print(df.columns)  # 看有哪些欄位

# 存成 CSV 檔案（方便之後使用）
df.to_csv('youbike_data.csv', index=False, encoding='utf-8-sig')