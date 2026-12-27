import json
import random
import os
import glob

def auto_merge():
    # 获取当前文件夹路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 找到文件夹里所有的 .json 文件
    json_files = glob.glob(os.path.join(current_dir, "*.json"))
    
    if len(json_files) < 2:
        print("❌ 没找到足够的 JSON 文件！请把数据和脚本放在同一个文件夹里。")
        input("按回车键退出...")
        return

    print(f"🔍 找到了 {len(json_files)} 个 JSON 文件，开始自动识别...")

    datasets = []
    
    # 读取所有文件并统计条数
    for file in json_files:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    datasets.append((file, data))
                    print(f"  - 读取 {os.path.basename(file)}: {len(data)} 条")
        except Exception:
            pass # 忽略不是标准JSON的文件（比如脚本自身产生的缓存）

    if len(datasets) < 2:
        print("❌ 读取失败，确保里面有两条完整的数据集（比如一个7000条，一个1万条）。")
        input("按回车键退出...")
        return

    # 按照数据条数从小到大排序，条数最少的判定为“专业数据”，条数最多的判定为“通识数据”
    datasets.sort(key=lambda x: len(x[1]))
    
    file1, data1 = datasets[0] # 少的（7094条）
    file2, data2 = datasets[1] # 多的（10000条）

    print("\n🎯 自动识别结果：")
    print(f"   👉 专业数据判定为: {os.path.basename(file1)} ({len(data1)} 条)")
    print(f"   👉 通识数据判定为: {os.path.basename(file2)} ({len(data2)} 条)")

    # 融合
    all_data = data1 + data2
    
    # 疯狂打乱
    print("\n🔀 正在疯狂打乱（Shuffle）...")
    random.shuffle(all_data)

    # 保存为炼丹专属的 .jsonl 格式
    output_file = os.path.join(current_dir, "final_train_data.jsonl")
    print(f"\n💾 正在生成终极炼丹文件: {output_file}")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        for item in all_data:
            if "instruction" in item and "output" in item:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
                
    print("\n" + "="*40)
    print(f"🎉 大功告成！总共融合了 {len(all_data)} 条数据！")
    print(f"📁 文件已保存在当前目录下：final_train_data.jsonl")
    print("="*40)
    input("\n任务完成！去上传炼丹吧，按回车键退出...")

if __name__ == "__main__":
    auto_merge()