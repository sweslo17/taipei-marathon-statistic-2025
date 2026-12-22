"""
常數定義
"""

# ISO 國家代碼對應中文名稱
COUNTRY_NAMES = {
    'TW': '台灣',
    'TPE': '台灣',
    'JP': '日本',
    'KE': '肯亞',
    'ET': '衣索比亞',
    'US': '美國',
    'HK': '香港',
    'CN': '中國',
    'MY': '馬來西亞',
    'SG': '新加坡',
    'KR': '韓國',
    'TH': '泰國',
    'PH': '菲律賓',
    'AU': '澳洲',
    'CA': '加拿大',
    'GB': '英國',
    'DE': '德國',
    'FR': '法國',
    'ID': '印尼',
    'VN': '越南',
    'IN': '印度',
    'MO': '澳門',
    'PT': '葡萄牙',
    'NZ': '紐西蘭',
    'ES': '西班牙',
    'IT': '義大利',
    'NL': '荷蘭',
    'BE': '比利時',
    'CH': '瑞士',
    'SE': '瑞典',
}

# 台灣國家代碼（資料中可能使用不同代碼）
TAIWAN_CODES = ['TPE', 'TW']

# 年齡組順序
AGE_GROUP_ORDER = [
    '19歲-',
    '20-29歲',
    '30-39歲',
    '40-49歲',
    '50-59歲',
    '60歲+',
    '視障選手',
]

# 圖表顏色
CHART_COLORS = {
    'male': '#4A90D9',
    'female': '#E91E63',
    'taiwan': '#4CAF50',
    'foreign': '#FF9800',
    'mean': 'red',
    'median': 'green',
    'q1': 'purple',
    'q3': 'orange',
}

# 跨賽事比較顏色（2025台北馬 vs 2026渣打馬）
RACE_COLORS = {
    'taipei': '#2E86AB',      # 冷色系藍色 - 台北馬
    'standard': '#F18F01',    # 暖色系橘色 - 渣打馬
    'taipei_light': '#7EC8E3',
    'standard_light': '#FFB84D',
}

# 配速策略顏色（程度色）
PACING_COLORS = {
    'negative_split': '#4ECDC4',  # 青綠色 - 最佳
    'stable': '#95D5B2',          # 淺綠色 - 穩健
    'tired': '#FFB347',           # 橘色 - 疲勞
    'bonk': '#FF6B6B',            # 紅色 - 撞牆
}

# 門檻達標顏色（速度程度）
THRESHOLD_COLORS = {
    'sub3': '#1A535C',        # 深青 - Sub 3
    'sub330': '#4ECDC4',      # 青綠 - Sub 3:30
    'sub4': '#95D5B2',        # 淺綠 - Sub 4
    'sub5': '#FFE66D',        # 黃色 - Sub 5
    'over5': '#FF6B6B',       # 淺紅 - Over 5
}

# 心理博弈顏色
PSYCHOLOGY_COLORS = {
    'precision': '#E63946',   # 紅色 - 精確壓線
    'safety': '#457B9D',      # 藍色 - 安全緩衝
}

# 重複參賽者分析顏色
REPEAT_RUNNER_COLORS = {
    'improved': '#4CAF50',    # 綠色 - 進步
    'declined': '#FF6B6B',    # 紅色 - 退步
    'unchanged': '#9E9E9E',   # 灰色 - 持平
}

# 重複參賽者分析 - 排除的常見姓名
# 這些名字太常見，無法確定是否為同一人
EXCLUDED_COMMON_NAMES = {
    '男': [
        '家豪', '志明', '建宏', '俊傑', '俊宏',
        '志豪', '志偉', '承翰', '冠宇', '志強',
        '明賢', '俊宇', '聖豪', '佳緯', '文斌',
        '俊德', '振凱',
    ],
    '女': [
        '淑芬', '淑惠', '美玲', '麗華', '美惠',
        '淑貞', '雅婷', '秀英', '淑娟', '秀琴',
        '雅文',
    ],
}
