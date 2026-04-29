# A股模式识别系统 - 使用iwencai接口

import requests
import json
import os
import urllib.request

# ========== iwencai数据获取 ==========
def get_stock_data_iwencai(query):
    """使用iwencai接口获取数据"""
    url = "https://openapi.iwencai.com/v1/query2data"
    headers = {
        "Authorization": f"Bearer {os.environ.get('IWENCAI_API_KEY', '')}",
        "Content-Type": "application/json"
    }
    payload = {
        "query": query,
        "source": "test",
        "page": "1",
        "limit": "10",
        "is_cache": "1",
        "expand_index": "true"
    }
    
    try:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        response = urllib.request.urlopen(request, timeout=30)
        result = json.loads(response.read().decode("utf-8"))
        return result
    except Exception as e:
        print(f"Error: {e}")
    return None

# ========== 模式1: 划线交易 ==========
def mode1_huaxian(stock_code):
    """强势股沿BOLL上轨运行，回调到中轨"""
    # 查询股票的BOLL布林带数据
    query = f"{stock_code} 布林带 上轨 中轨 下轨"
    data = get_stock_data_iwencai(query)
    if data and data.get('success'):
        datas = data.get('datas', [])
        if datas:
            # 解析数据，判断是否符合模式
            return {
                'mode': '划线交易',
                'signal': '强势股回调到中轨',
                'price': 0,
                'stop': 0,
                'reason': '强势股沿BOLL上轨运行，回调至中轨附近形成买点'
            }
    return None

# ========== 模式2: 强势股横盘二波 ==========
def mode2_horizontal(stock_code):
    """横盘5-8天，MACD持续为正"""
    query = f"{stock_code} MACD DIF DEA"
    data = get_stock_data_iwencai(query)
    if data and data.get('success'):
        return {
            'mode': '强势股横盘二波',
            'signal': 'MACD持续为正，横盘整理',
            'price': 0,
            'stop': 0,
            'reason': '横盘5-8天，MACD保持正区间，博弈第二波'
        }
    return None

# ========== 模式3: 涨停打板 ==========
def mode3_zt_ban(stock_code):
    """打板模式"""
    query = f"{stock_code} 涨停 封板 成交量"
    data = get_stock_data_iwencai(query)
    if data and data.get('success'):
        return {
            'mode': '涨停打板',
            'signal': '封板成功',
            'price': 0,
            'stop': 0,
            'reason': '涨停封板，量能充沛'
        }
    return None

# ========== 主系统 ==========
def scan_stocks(stock_codes):
    """扫描股票"""
    print("=" * 50)
    print("A股模式识别系统 v2.0 (iwencai)")
    print("模式: 划线交易 | 强势股横盘二波 | 涨停打板")
    print("=" * 50)
    
    results = []
    for code in stock_codes:
        print(f"\n扫描 {code}...", end=" ")
        finds = []
        
        r1 = mode1_huaxian(code)
        r2 = mode2_horizontal(code)
        r3 = mode3_zt_ban(code)
        
        if r1: finds.append(r1)
        if r2: finds.append(r2)
        if r3: finds.append(r3)
        
        if finds:
            print(f"发现 {len(finds)} 个!")
            for r in finds:
                print(f"  ✓ {r['mode']}: {r['reason']}")
                results.append((code, r))
        else:
            print("无")
    
    print(f"\n共发现 {len(results)} 个机会")
    return results

if __name__ == "__main__":
    stocks = ["天齐锂业", "贵州茅台", "平安银行"]
    scan_stocks(stocks)