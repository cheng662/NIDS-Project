import sys
import os
import time

# 添加项目根目录到路径
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.modules.features.intelligent_feature_extraction import get_intelligent_extractor

def test_feature_extraction():
    extractor = get_intelligent_extractor()
    print("🚀 启动智能化特征提取测试...")
    
    # 模拟流：192.168.1.10 -> 192.168.1.1 (TCP 80)
    # 第一个包定义了正向 (fwd): 192.168.1.10 -> 192.168.1.1
    mock_packets = [
        {'src_ip': '192.168.1.10', 'dst_ip': '192.168.1.1', 'src_port': 54321, 'dst_port': 80, 'protocol': 6, 'size': 64, 'timestamp': time.time()},
        {'src_ip': '192.168.1.1', 'dst_ip': '192.168.1.10', 'src_port': 80, 'dst_port': 54321, 'protocol': 6, 'size': 128, 'timestamp': time.time() + 0.1},
        {'src_ip': '192.168.1.10', 'dst_ip': '192.168.1.1', 'src_port': 54321, 'dst_port': 80, 'protocol': 6, 'size': 1500, 'timestamp': time.time() + 0.2},
        {'src_ip': '192.168.1.1', 'dst_ip': '192.168.1.10', 'src_port': 80, 'dst_port': 54321, 'protocol': 6, 'size': 1500, 'timestamp': time.time() + 0.3},
    ]
    
    flow_key = None
    for pkt in mock_packets:
        flow_key = extractor.process_packet(pkt)
        print(f"  - 处理包: {pkt['src_ip']}:{pkt['src_port']} -> {pkt['dst_ip']}:{pkt['dst_port']} (size={pkt['size']})")
    
    # 获取特征
    feats = extractor.get_flow_features(flow_key)
    
    print("\n✅ 特征提取结果:")
    print(f"  - 流持续时间: {feats['flow_duration']:.4f}s")
    print(f"  - 正向包数 (fwd): {feats['tot_fwd_pkts']}")
    print(f"  - 反向包数 (bwd): {feats['tot_bwd_pkts']}")
    print(f"  - 正向平均包大小: {feats['fwd_pkt_len_mean']}")
    print(f"  - 反向平均包大小: {feats['bwd_pkt_len_mean']}")
    print(f"  - 流量速率 (pkts/sec): {feats['flow_pkts_per_sec']:.2f}")
    
    # 验证逻辑：10->1 应为 fwd，1->10 应为 bwd
    if feats['tot_fwd_pkts'] == 2 and feats['tot_bwd_pkts'] == 2:
        print("\n🎉 测试通过！智能化特征提取逻辑正常。")
    else:
        print(f"\n❌ 测试失败：特征计数不正确 (fwd={feats['tot_fwd_pkts']}, bwd={feats['tot_bwd_pkts']})")

if __name__ == "__main__":
    test_feature_extraction()
