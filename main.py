"""
YouBike 台北市站點使用模式分析 - 逐行解說版
每一段都有詳細註解,幫助初學者理解
"""

# ========================================
# 第一部分: 匯入需要的工具 (像是打開工具箱)
# ========================================

import pandas as pd           # pandas: 處理表格資料的神器
import matplotlib.pyplot as plt  # matplotlib: 畫圖用
import seaborn as sns         # seaborn: 畫更漂亮的圖
from datetime import datetime # datetime: 處理時間
import json                   # json: 讀取 JSON 格式資料
import urllib.request         # urllib: 從網路下載資料

# ========================================
# 設定中文字型 (不然圖表會變成口口口)
# ========================================
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'Microsoft JhengHei']
plt.rcParams['axes.unicode_minus'] = False

# ========================================
# 函數 1: 下載 YouBike 資料
# ========================================
def fetch_youbike_data():
    """
    從台北市政府開放平台下載即時 YouBike 資料
    回傳: pandas DataFrame (就像 Excel 表格)
    """
    
    # 台北市政府的 YouBike 資料網址
    url = "https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json"
    
    print("正在下載 YouBike 資料...")
    
    # 開啟網址並讀取資料
    with urllib.request.urlopen(url) as response:
        # 把網路資料轉成 Python 可以讀的格式
        data = json.loads(response.read().decode())
    
    # 把資料轉成表格 (DataFrame)
    df = pd.DataFrame(data)
    
    print(f"成功載入 {len(df)} 個站點資料!")
    return df

# ========================================
# 函數 2: 分析熱門站點
# ========================================
def analyze_popular_stations(df):
    """
    找出最熱門的 YouBike 站點
    
    參數: df = 包含所有站點資料的表格
    
    熱門的定義: 使用率高 = 車位大多被借走
    """
    
    # --- 步驟 2.1: 計算每個站點的總車位數 ---
    # 總車位 = 可借的車 + 可還的空位
    df['total_spots'] = (
        df['available_rent_bikes'].astype(int) +  # 可借的車
        df['available_return_bikes'].astype(int)  # 可還的空位
    )
    
    # --- 步驟 2.2: 計算使用率 ---
    # 使用率 = (總車位 - 空位) / 總車位
    # 例如: 20 個車位,剩 5 個空位 → 使用率 = (20-5)/20 = 0.75 = 75%
    df['usage_rate'] = (
        df['total_spots'] - df['available_return_bikes'].astype(int)
    ) / df['total_spots']
    
    # --- 步驟 2.3: 找出使用率最高的前 10 名 ---
    top_stations = df.nlargest(10, 'usage_rate')[
        ['sna', 'sarea', 'usage_rate', 'available_rent_bikes']
    ]
    # sna = 站點名稱
    # sarea = 行政區
    # usage_rate = 使用率
    # available_rent_bikes = 目前可借車輛數
    
    print("\n🏆 前 10 名熱門站點:")
    print(top_stations.to_string(index=False))
    
    # --- 步驟 2.4: 畫圖 ---
    plt.figure(figsize=(12, 6))  # 設定圖表大小
    
    # 畫橫條圖 (barh = horizontal bar)
    plt.barh(
        top_stations['sna'],       # Y軸: 站點名稱
        top_stations['usage_rate'], # X軸: 使用率
        color='steelblue'          # 顏色
    )
    
    plt.xlabel('使用率')
    plt.title('YouBike 前 10 名熱門站點', fontsize=16, fontweight='bold')
    plt.tight_layout()  # 自動調整版面
    
    # 儲存圖片
    plt.savefig('熱門站點.png', dpi=300, bbox_inches='tight')
    print("✅ 圖表已儲存: 熱門站點.png")
    plt.show()  # 顯示圖片
    
    return top_stations

# ========================================
# 函數 3: 偵測失衡站點 ⭐⭐⭐ (你最感興趣的!)
# ========================================
def detect_imbalanced_stations(df):
    """
    找出「租借失衡」的站點
    
    兩種失衡:
    1. 供過於求: 一直有很多車,但沒人借 (車輛佔比 > 80%)
    2. 供不應求: 一直沒車可借 (車輛佔比 < 20%)
    
    為什麼重要?
    - YouBike 需要知道哪些站點要「調度車輛」
    - 供過於求 → 把車移走
    - 供不應求 → 補充車輛
    """
    
    # --- 步驟 3.1: 計算車輛佔比 ---
    df['total_spots'] = (
        df['available_rent_bikes'].astype(int) + 
        df['available_return_bikes'].astype(int)
    )
    
    # 車輛佔比 = 可借車輛 / 總車位
    # 例如: 20 車位有 18 台車 → 佔比 = 18/20 = 0.9 = 90%
    df['bike_ratio'] = df['available_rent_bikes'].astype(int) / df['total_spots']
    
    # --- 步驟 3.2: 定義失衡標準 ---
    
    # 供過於求: 80% 以上都是車 (沒人借)
    oversupply = df[df['bike_ratio'] > 0.8]
    
    # 供不應求: 只剩 20% 以下有車 (車不夠)
    undersupply = df[df['bike_ratio'] < 0.2]
    
    # --- 步驟 3.3: 顯示結果 ---
    print("\n⚠️  供過於求站點 (一直有車沒人借):")
    print(oversupply[['sna', 'sarea', 'available_rent_bikes', 'total_spots']].head(10).to_string(index=False))
    
    print("\n⚠️  供不應求站點 (一直沒車可借):")
    print(undersupply[['sna', 'sarea', 'available_rent_bikes', 'total_spots']].head(10).to_string(index=False))
    
    # --- 步驟 3.4: 畫對比圖 ---
    plt.figure(figsize=(14, 6))
    
    # 左邊圖: 供過於求
    plt.subplot(1, 2, 1)  # (1列, 2欄, 第1個位置)
    if len(oversupply) > 0:
        top_oversupply = oversupply.nlargest(10, 'bike_ratio')
        plt.barh(top_oversupply['sna'], top_oversupply['bike_ratio'], color='orange')
        plt.xlabel('車輛佔比')
        plt.title('供過於求站點 TOP 10', fontweight='bold')
    
    # 右邊圖: 供不應求
    plt.subplot(1, 2, 2)  # (1列, 2欄, 第2個位置)
    if len(undersupply) > 0:
        top_undersupply = undersupply.nsmallest(10, 'bike_ratio')
        plt.barh(top_undersupply['sna'], top_undersupply['bike_ratio'], color='red')
        plt.xlabel('車輛佔比')
        plt.title('供不應求站點 TOP 10', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('失衡站點分析.png', dpi=300, bbox_inches='tight')
    print("\n✅ 圖表已儲存: 失衡站點分析.png")
    plt.show()
    
    return oversupply, undersupply

# ========================================
# 函數 4: 區域分析
# ========================================
def analyze_by_area(df):
    """
    分析各行政區的 YouBike 使用狀況
    
    例如: 信義區 vs 北投區,哪個比較愛用 YouBike?
    """
    
    # 計算總車位
    df['total_spots'] = (
        df['available_rent_bikes'].astype(int) + 
        df['available_return_bikes'].astype(int)
    )
    
    # --- 步驟 4.1: 依照行政區分組統計 ---
    # groupby 就像 Excel 的「樞紐分析表」
    area_stats = df.groupby('sarea').agg({
        'sna': 'count',  # 每個區有幾個站點
        'available_rent_bikes': 'sum',  # 該區總共有多少車可借
        'total_spots': 'sum'  # 該區總共有多少車位
    }).rename(columns={'sna': 'station_count'})
    
    # --- 步驟 4.2: 計算平均使用率 ---
    area_stats['avg_usage'] = (
        area_stats['total_spots'] - area_stats['available_rent_bikes']
    ) / area_stats['total_spots']
    
    # 依照使用率排序
    area_stats = area_stats.sort_values('avg_usage', ascending=False)
    
    print("\n📍 各行政區使用統計:")
    print(area_stats.head(10))
    
    # --- 步驟 4.3: 畫長條圖 ---
    plt.figure(figsize=(12, 6))
    plt.bar(
        area_stats.index[:10],      # X軸: 行政區名稱
        area_stats['avg_usage'][:10], # Y軸: 平均使用率
        color='teal'
    )
    plt.xlabel('行政區')
    plt.ylabel('平均使用率')
    plt.title('各行政區 YouBike 使用率排名', fontsize=16, fontweight='bold')
    plt.xticks(rotation=45)  # 文字轉 45 度,避免重疊
    plt.tight_layout()
    plt.savefig('行政區分析.png', dpi=300, bbox_inches='tight')
    print("✅ 圖表已儲存: 行政區分析.png")
    plt.show()

# ========================================
# 主程式 (從這裡開始執行!)
# ========================================
if __name__ == "__main__":
    """
    這是程式的「起點」
    Python 會從這裡開始執行
    """
    
    print("=" * 50)
    print("YouBike 台北市站點使用模式分析")
    print("=" * 50)
    
    # === 步驟 1: 下載資料 ===
    df = fetch_youbike_data()
    
    # === 步驟 2: 分析熱門站點 ===
    print("\n" + "=" * 50)
    analyze_popular_stations(df)
    
    # === 步驟 3: 偵測失衡站點 (重點!) ===
    print("\n" + "=" * 50)
    detect_imbalanced_stations(df)
    
    # === 步驟 4: 區域分析 ===
    print("\n" + "=" * 50)
    analyze_by_area(df)
    
    print("\n" + "=" * 50)
    print("✅ 分析完成! 所有圖表已儲存")
    print("=" * 50)


# ========================================
# 🎓 學習重點整理
# ========================================
"""
1. pandas 常用功能:
   - pd.DataFrame(): 建立表格
   - df['欄位名稱']: 選取某一欄
   - df.groupby(): 分組統計
   - df.nlargest(): 找出最大的 N 筆

2. 計算邏輯:
   - 使用率 = (總車位 - 空位) / 總車位
   - 車輛佔比 = 可借車輛 / 總車位

3. 視覺化:
   - plt.barh(): 橫條圖
   - plt.bar(): 直條圖
   - plt.savefig(): 儲存圖片

4. 函數觀念:
   - def 函數名稱(): 定義函數
   - return: 回傳結果
   - 參數: 傳入函數的資料

🎯 接下來你可以:
1. 試著修改參數 (例如改成 Top 20)
2. 改變圖表顏色
3. 調整失衡的標準 (80% → 70%?)
4. 加上你自己的分析想法!
"""