import numpy as np
import pandas as pd
from collections import defaultdict
import time

class IntelligentFeatureExtractor:
    """
    智能化特征提取模块：实现基础统计特征 + 流量特征提取。
    支持从数据流 (Packet Streams) 中提取流式特征。
    """
    
    def __init__(self):
        # 存储流数据，key 为 5 元组
        self.flow_data = defaultdict(lambda: {
            'fwd_pkts': [],
            'bwd_pkts': [],
            'fwd_iat': [],
            'bwd_iat': [],
            'start_time': 0,
            'last_time': 0,
            'fwd_last_time': 0,
            'bwd_last_time': 0,
            'fwd_flags': [],
            'bwd_flags': [],
            'initiator_ip': None,
            'initiator_port': None
        })

    def extract_basic_stats(self, values):
        """
        提取基础统计特征 (Basic Statistical Features)
        """
        if not values:
            return {
                'min': 0, 'max': 0, 'mean': 0, 'std': 0, 'var': 0
            }
        
        arr = np.array(values)
        return {
            'min': float(np.min(arr)),
            'max': float(np.max(arr)),
            'mean': float(np.mean(arr)),
            'std': float(np.std(arr)),
            'var': float(np.var(arr))
        }

    def process_packet(self, packet_info):
        """
        处理单个数据包信息，更新流状态。
        packet_info: {
            'src_ip', 'dst_ip', 'src_port', 'dst_port', 'protocol', 
            'size', 'timestamp', 'flags'
        }
        """
        # 生成规范化的 5 元组作为 flow_key
        ip_pair = sorted([packet_info['src_ip'], packet_info['dst_ip']])
        port_pair = sorted([packet_info['src_port'], packet_info['dst_port']])
        flow_key = (ip_pair[0], ip_pair[1], port_pair[0], port_pair[1], packet_info['protocol'])
        
        flow = self.flow_data[flow_key]
        
        # 记录流的第一个包作为正向发起者
        if flow['initiator_ip'] is None:
            flow['initiator_ip'] = packet_info['src_ip']
            flow['initiator_port'] = packet_info['src_port']
            flow['start_time'] = packet_info['timestamp']
        
        # 判断方向
        is_fwd = (packet_info['src_ip'] == flow['initiator_ip'] and 
                  packet_info['src_port'] == flow['initiator_port'])
        
        current_time = packet_info['timestamp']
        if is_fwd:
            flow['fwd_pkts'].append(packet_info['size'])
            if flow['fwd_last_time'] != 0:
                flow['fwd_iat'].append(current_time - flow['fwd_last_time'])
            flow['fwd_last_time'] = current_time
            flow['fwd_flags'].append(packet_info.get('flags', ''))
        else:
            flow['bwd_pkts'].append(packet_info['size'])
            if flow['bwd_last_time'] != 0:
                flow['bwd_iat'].append(current_time - flow['bwd_last_time'])
            flow['bwd_last_time'] = current_time
            flow['bwd_flags'].append(packet_info.get('flags', ''))
            
        flow['last_time'] = current_time
        return flow_key

    def get_flow_features(self, flow_key):
        """
        为指定流计算并返回所有智能化特征 (Traffic Features + Statistical Features)
        """
        if flow_key not in self.flow_data:
            return None
            
        flow = self.flow_data[flow_key]
        duration = flow['last_time'] - flow['start_time']
        
        # 1. 流量特征 (Traffic Features)
        fwd_count = len(flow['fwd_pkts'])
        bwd_count = len(flow['bwd_pkts'])
        total_count = fwd_count + bwd_count
        
        fwd_bytes = sum(flow['fwd_pkts'])
        bwd_bytes = sum(flow['bwd_pkts'])
        total_bytes = fwd_bytes + bwd_bytes
        
        # 2. 基础统计特征 (Statistical Features)
        fwd_pkt_stats = self.extract_basic_stats(flow['fwd_pkts'])
        bwd_pkt_stats = self.extract_basic_stats(flow['bwd_pkts'])
        fwd_iat_stats = self.extract_basic_stats(flow['fwd_iat'])
        bwd_iat_stats = self.extract_basic_stats(flow['bwd_iat'])
        
        # 3. 构造综合特征向量
        features = {
            # 基础流信息
            'flow_duration': duration,
            'tot_fwd_pkts': fwd_count,
            'tot_bwd_pkts': bwd_count,
            'tot_fwd_pkts_size': fwd_bytes,
            'tot_bwd_pkts_size': bwd_bytes,
            
            # 包大小统计
            'fwd_pkt_len_max': fwd_pkt_stats['max'],
            'fwd_pkt_len_min': fwd_pkt_stats['min'],
            'fwd_pkt_len_mean': fwd_pkt_stats['mean'],
            'fwd_pkt_len_std': fwd_pkt_stats['std'],
            'bwd_pkt_len_max': bwd_pkt_stats['max'],
            'bwd_pkt_len_min': bwd_pkt_stats['min'],
            'bwd_pkt_len_mean': bwd_pkt_stats['mean'],
            'bwd_pkt_len_std': bwd_pkt_stats['std'],
            
            # 时间间隔统计 (IAT)
            'flow_iat_mean': self.extract_basic_stats(flow['fwd_iat'] + flow['bwd_iat'])['mean'],
            'fwd_iat_tot': sum(flow['fwd_iat']),
            'fwd_iat_mean': fwd_iat_stats['mean'],
            'fwd_iat_std': fwd_iat_stats['std'],
            'bwd_iat_tot': sum(flow['bwd_iat']),
            'bwd_iat_mean': bwd_iat_stats['mean'],
            'bwd_iat_std': bwd_iat_stats['std'],
            
            # 速率特征
            'fwd_pkts_per_sec': fwd_count / duration if duration > 0 else 0,
            'bwd_pkts_per_sec': bwd_count / duration if duration > 0 else 0,
            'flow_pkts_per_sec': total_count / duration if duration > 0 else 0,
            'flow_bytes_per_sec': total_bytes / duration if duration > 0 else 0
        }
        
        return features

    def get_all_active_flows(self):
        """返回所有活动流的特征"""
        results = []
        for key in list(self.flow_data.keys()):
            feats = self.get_flow_features(key)
            if feats:
                results.append({
                    'flow_key': key,
                    'features': feats
                })
        return results

def get_intelligent_extractor():
    """工厂函数"""
    return IntelligentFeatureExtractor()
