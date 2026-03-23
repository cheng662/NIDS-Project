"""
AI检测器模块
使用训练好的机器学习模型进行入侵检测
"""

import joblib
import numpy as np
import pandas as pd
import psutil
import logging
from datetime import datetime
import os
import sys

# 导入黄博波开发的特征工程模块
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))
try:
    from src.modules.features.pipeline import run_feature_engineering_pipeline
    # 新增智能化特征提取模块
    from src.modules.features.intelligent_feature_extraction import get_intelligent_extractor
    HAS_ADVANCED_FE = True
except ImportError:
    HAS_ADVANCED_FE = False
    # 兼容性处理
    def get_intelligent_extractor(): return None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIDetector:
    def __init__(self, model_path, preprocessor_path):
        """初始化AI检测器"""
        try:
            # 加载模型
            logger.info(f"加载AI模型: {model_path}")
            if model_path.endswith('.h5') or model_path.endswith('.keras'):
                import tensorflow as tf
                self.model = tf.keras.models.load_model(model_path)
                self.is_deep_learning = True
            else:
                self.model = joblib.load(model_path)
                self.is_deep_learning = False

            # 加载预处理器
            logger.info(f"加载预处理器: {preprocessor_path}")
            preprocessor_data = joblib.load(preprocessor_path)
            self.scaler = preprocessor_data['scaler']
            self.label_encoders = preprocessor_data['label_encoders']
            self.feature_columns = preprocessor_data['feature_columns']
            self.categorical_features = preprocessor_data['categorical_features']
            self.numerical_features = preprocessor_data['numerical_features']

            logger.info("✅ AI模型加载成功")
            self.is_loaded = True

            # --- 新增功能：初始化智能化特征提取器 ---
            self.intelligent_extractor = get_intelligent_extractor()
            if self.intelligent_extractor:
                logger.info("✅ 智能化特征提取器已就绪")
            # ------------------------------------

        except Exception as e:
            logger.error(f"❌ AI模型加载失败: {e}")
            self.is_loaded = False
            raise

    def extract_features_from_system(self):
        """从当前系统状态提取特征"""
        try:
            # 获取网络统计
            net_io = psutil.net_io_counters()
            net_connections = psutil.net_connections()

            # 获取系统资源
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()

            # 构造特征向量（简化版，映射到NSL-KDD特征空间）
            # 注意：这是一个简化的映射，实际应用中需要更精确的特征提取
            features = {
                # 网络流量特征
                'duration': 0,  # 连接持续时间（简化）
                'src_bytes': net_io.bytes_sent,
                'dst_bytes': net_io.bytes_recv,
                'land': 0,
                'wrong_fragment': 0,
                'urgent': 0,

                # 内容特征
                'hot': 0,
                'num_failed_logins': 0,
                'logged_in': 1,
                'num_compromised': 0,
                'root_shell': 0,
                'su_attempted': 0,
                'num_root': 0,
                'num_file_creations': 0,
                'num_shells': 0,
                'num_access_files': 0,
                'num_outbound_cmds': 0,
                'is_host_login': 0,
                'is_guest_login': 0,

                # 流量统计特征
                'count': len(net_connections),
                'srv_count': len([c for c in net_connections if c.status == 'ESTABLISHED']),
                'serror_rate': 0.0,
                'srv_serror_rate': 0.0,
                'rerror_rate': 0.0,
                'srv_rerror_rate': 0.0,
                'same_srv_rate': 0.5,
                'diff_srv_rate': 0.5,
                'srv_diff_host_rate': 0.0,

                # 主机特征
                'dst_host_count': len(net_connections),
                'dst_host_srv_count': len([c for c in net_connections if c.status == 'ESTABLISHED']),
                'dst_host_same_srv_rate': 0.5,
                'dst_host_diff_srv_rate': 0.5,
                'dst_host_same_src_port_rate': 0.0,
                'dst_host_srv_diff_host_rate': 0.0,
                'dst_host_serror_rate': 0.0,
                'dst_host_srv_serror_rate': 0.0,
                'dst_host_rerror_rate': 0.0,
                'dst_host_srv_rerror_rate': 0.0,

                # 类别特征（使用默认值）
                'protocol_type': 'tcp',
                'service': 'http',
                'flag': 'SF'
            }

            return features

        except Exception as e:
            logger.error(f"特征提取错误: {e}")
            return None

    def preprocess_features(self, features):
        """预处理特征 (标准模式)"""
        try:
            # 转换为DataFrame
            df = pd.DataFrame([features])
            
            # 如果启用了高级特征工程，执行融合等操作
            if HAS_ADVANCED_FE:
                # 暂时只对单样本执行融合（窗口为1）
                # 注意：实际生产中需要维护一个滑动窗口缓冲区
                df = run_feature_engineering_pipeline(df)[0]
                
            # 编码类别特征
            for col in self.categorical_features:
                if col in df.columns:
                    value = str(df[col].iloc[0])
                    if value in self.label_encoders[col].classes_:
                        df[col] = self.label_encoders[col].transform([value])[0]
                    else:
                        df[col] = -1  # 未知类别

            # 确保所有特征都存在
            for col in self.feature_columns:
                if col not in df.columns:
                    df[col] = 0

            # 按正确顺序选择特征
            X = df[self.feature_columns]

            # 标准化数值特征
            X[self.numerical_features] = self.scaler.transform(X[self.numerical_features])

            return X

        except Exception as e:
            logger.error(f"特征预处理错误: {e}")
            return None

    def predict(self, features=None):
        """预测是否为攻击"""
        try:
            # 如果没有提供特征，从系统提取
            if features is None:
                features = self.extract_features_from_system()

            if features is None:
                return None, None

            # 预处理特征
            X = self.preprocess_features(features)

            if X is None:
                return None, None

            # 预测
            if self.is_deep_learning:
                attack_probability = float(self.model.predict(X, verbose=0)[0][0])
                prediction = 1 if attack_probability > 0.5 else 0
                normal_probability = 1.0 - attack_probability
            else:
                prediction = self.model.predict(X)[0]
                if hasattr(self.model, "predict_proba"):
                    probability = self.model.predict_proba(X)[0]
                    normal_probability = float(probability[0])
                    attack_probability = float(probability[1])
                else:
                    attack_probability = 0.5
                    normal_probability = 0.5

            # 返回结果
            result = {
                'is_attack': bool(prediction == 1),
                'confidence': attack_probability,
                'normal_probability': normal_probability,
                'attack_probability': attack_probability,
                'timestamp': datetime.now().isoformat()
            }

            return result, features

        except Exception as e:
            logger.error(f"AI预测错误: {e}")
            return None, None

    # --- 新增功能：智能化特征提取与预测接口 ---
    def extract_intelligent_features(self, packet_info):
        """从数据包信息中提取智能化特征"""
        if not hasattr(self, 'intelligent_extractor') or not self.intelligent_extractor:
            return self.extract_features_from_system()
        
        try:
            # 1. 更新流状态并提取特征
            flow_key = self.intelligent_extractor.process_packet(packet_info)
            intelligent_feats = self.intelligent_extractor.get_flow_features(flow_key)
            
            # 2. 合并系统特征和智能化特征
            system_feats = self.extract_features_from_system()
            if system_feats:
                system_feats.update(intelligent_feats)
                return system_feats
            return intelligent_feats
            
        except Exception as e:
            logger.error(f"智能化特征提取失败: {e}")
            return self.extract_features_from_system()

    def predict_intelligent(self, packet_info=None, features=None):
        """智能化预测接口：支持直接传入数据包信息"""
        if features is None and packet_info is not None:
            features = self.extract_intelligent_features(packet_info)
        return self.predict(features=features)
    # ---------------------------------------

    def detect_threats(self):
        """检测威胁（返回威胁列表）"""
        result, features = self.predict()

        if result is None:
            return []

        if result['is_attack']:
            return [{
                'type': 'AI检测异常',
                'severity': '高危',
                'description': f'AI引擎检测到潜在威胁，置信度: {result["confidence"]:.2%}',
                'timestamp': result['timestamp']
            }]
        return []

if __name__ == '__main__':
    # 测试
    model_path = 'model/nids_model.pkl'
    preprocessor_path = 'model/preprocessor.pkl'
    
    if os.path.exists(model_path) and os.path.exists(preprocessor_path):
        detector = AIDetector(model_path, preprocessor_path)
        result, feats = detector.predict()
        print(f"预测结果: {result}")
    else:
        print("模型或预处理器不存在")
