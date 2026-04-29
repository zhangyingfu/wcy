# A股模式识别系统 - 三种交易模式

import requests
import json
import pandas as pd
from datetime import datetime, timedelta

# ========== 数据获取 ==========
def get_stock_data(stock_code, days=60):
    """获取股票历史数据"""
    url = f"https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": f"1.{stock_code}",
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "klt": "101",
        "fqt": "1",
        "end": "20500101",
        "lmt": str(days)
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        if data.get("data") and data["data"].get("klines"):
            klines = data["data"]["klines"]
            dates, opens, highs, lows, closes, volumes = [], [], [], [], [], []
            for line in klines:
                parts = line.split(",")
                dates.append(parts[0])
                opens.append(float(parts[1]))
                highs.append(float(parts[2]))
                lows.append(float(parts[3]))
                closes.append(float(parts[4]))
                volumes.append(float(parts[5]))
            return pd.DataFrame({
                'date': dates, 'open': opens, 'high': highs, 
                'low': lows, 'close': closes, 'volume': volumes
            })
    except Exception as e:
        print(f"Error: {e}")
    return None

# ========== 布林带 ==========
def calculate_boll(df, period=20):
    df = df.copy()
    df['mid'] = df['close'].rolling(window=period).mean()
    df['std'] = df['close'].rolling(window=period).std()
    df['upper'] = df['mid'] + 2 * df['std']
    df['lower'] = df['mid'] - 2 * df['std']
    return df

# ========== MACD ==========
def calculate_macd(df, fast=12, slow=26, signal=9):
    df = df.copy()
    ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
    df['dif'] = ema_fast - ema_slow
    df['dea'] = df['dif'].ewm(span=signal, adjust=False).mean()
    df['macd'] = 2 * (df['dif'] - df['dea'])
    return df

# ========== 模式1: 划线交易 ==========
def mode1_huaxian(df):
    """强势股沿BOLL上轨运行，回调到中轨"""
    if len(df) < 20:
        return None
    df = calculate_boll(df)
    latest = df.iloc[-1]
    prev5 = df.iloc[-6:-1]
    
    # 条件1: 沿上轨运行
    near_upper = (latest['close'] - latest['upper']) / latest['upper'] < 0.03
    above_mid = (prev5['close'] > prev5['mid']).sum() >= 4
    pullback = (latest['upper'] - latest['close']) / latest['upper']
    pullback_ok = 0.02 < pullback < 0.15
    
    if near_upper and above_mid and pullback_ok:
        return {
            'mode': '划线交易',
            'signal': '强势股回调到中轨',
            'price': round(latest['mid'] * 1.02, 2),
            'stop': round(latest['lower'], 2),
            'reason': '强势股沿BOLL上轨运行，回调至中轨附近形成买点'
        }
    return None

# ========== 模式2: 强势股横盘二波 ==========
def mode2_horizontal(df):
    """横盘5-8天，MACD持续为正"""
    if len(df) < 30:
        return None
    df = calculate_macd(df)
    latest = df.iloc[-1]
    recent = df.iloc[-10:]
    
    price_range = (recent['high'].max() - recent['low'].min()) / recent['low'].min()
    macd_positive = (df.iloc[-8:]['dif'] > 0).sum() >= 5
    
    if price_range < 0.10 and macd_positive and latest['dif'] > 0:
        return {
            'mode': '强势股��盘二波',
            'signal': 'MACD持续为正，横盘整理',
            'price': round(latest['close'] * 1.02, 2),
            'stop': round(recent['low'].min() * 0.98, 2),
            'reason': '横盘5-8天，MACD保持正区间，博弈第二波'
        }
    return None

# ========== 模式3: 涨停打板 ==========
def mode3_zt_ban(df):
    """打板模式"""
    if len(df) < 5:
        return None
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    zt_price = latest['close'] * 1.095
    is_zt = latest['high'] >= zt_price * 0.98
    vol_ratio = latest['volume'] / prev['volume'] if prev['volume'] > 0 else 0
    
    if is_zt and vol_ratio > 1.5:
        return {
            'mode': '涨停打板',
            'signal': '封板成功',
            'price': round(latest['close'], 2),
            'stop': round(latest['low'] * 0.97, 2),
            'reason': f'涨停封板，量比{vol_ratio:.1f}'
        }
    return None

# ========== 主系统 ==========
def scan_stocks(stock_codes):
    """扫描股票"""
    print("=" * 50)
    print("A股模式识别系统 v1.0")
    print("模式: 划线交易 | 强势股横盘二波 | 涨停打板")
    print("=" * 50)
    
    results = []
    for code in stock_codes:
        print(f"\n扫描 {code}...", end=" ")
        df = get_stock_data(code)
        if df is None or len(df) < 30:
            print("数据不足")
            continue
        
        finds = []
        r1 = mode1_huaxian(df)
        r2 = mode2_horizontal(df)
        r3 = mode3_zt_ban(df)
        
        if r1: finds.append(r1)
        if r2: finds.append(r2)
        if r3: finds.append(r3)
        
        if finds:
            print(f"发现 {len(finds)} 个模式!")
            for r in finds:
                print(f"  ✓ {r['mode']}: {r['signal']}")
                print(f"    建议价: {r['price']}, 止损: {r['stop']}")
                print(f"    理由: {r['reason']}")
                results.append((code, r))
        else:
            print("无")
    
    print(f"\n共发现 {len(results)} 个机会")
    return results

if __name__ == "__main__":
    # 测试
    stocks = ["000001", "600519", "002466"]
    scan_stocks(stocks)