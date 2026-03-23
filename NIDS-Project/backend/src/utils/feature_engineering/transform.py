import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler, LabelEncoder

def encode_features(df):
    """对非数值列进行 Label Encoding"""
    df_encoded = df.copy()
    label_encoders = {}
    for col in df_encoded.columns:
        if df_encoded[col].dtype == 'object':
            le = LabelEncoder()
            df_encoded[col] = le.fit_transform(df_encoded[col].astype(str))
            label_encoders[col] = le
    return df_encoded, label_encoders

def scale_features(df):
    """特征标准化"""
    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(df)
    return pd.DataFrame(scaled_data, columns=df.columns), scaler

def apply_pca(df, n_components=0.95):
    """应用 PCA 降维"""
    pca = PCA(n_components=n_components)
    pca_data = pca.fit_transform(df)
    columns = [f'PC{i+1}' for i in range(pca_data.shape[1])]
    return pd.DataFrame(pca_data, columns=columns), pca

def apply_tsne(df, n_components=2, perplexity=30, n_iter=1000):
    """应用 t-SNE 降维（主要用于可视化）"""
    tsne = TSNE(n_components=n_components, perplexity=perplexity, n_iter=n_iter, random_state=42)
    tsne_data = tsne.fit_transform(df)
    columns = [f'TSNE{i+1}' for i in range(n_components)]
    return pd.DataFrame(tsne_data, columns=columns), tsne

def apply_smote(X, y, sampling_strategy='auto', random_state=42):
    """
    智能化数据平衡处理 (自适应 SMOTE)
    采用 SMOTE 过采样缓解样本不均衡问题 (Chawla et al., 2002)
    
    参数:
    - X: 特征矩阵 (DataFrame or ndarray)
    - y: 标签向量 (Series or ndarray)
    - sampling_strategy: 采样策略
    - random_state: 随机种子
    
    返回:
    - 平衡后的 X_resampled, y_resampled
    """
    try:
        from imblearn.over_sampling import SMOTE
        import logging
        logger = logging.getLogger(__name__)
        
        # 检查样本数是否过少
        class_counts = pd.Series(y).value_counts()
        min_samples = class_counts.min()
        
        # SMOTE 需要至少 k_neighbors + 1 个样本
        k_neighbors = min(5, max(1, min_samples - 1))
        
        if min_samples < 2:
            logger.warning(f"⚠️ 少数类样本过少 ({min_samples})，跳过 SMOTE 平衡处理")
            return X, y
            
        logger.info(f"🚀 正在执行自适应 SMOTE 平衡处理 (k_neighbors={k_neighbors})...")
        smote = SMOTE(sampling_strategy=sampling_strategy, k_neighbors=k_neighbors, random_state=random_state)
        X_resampled, y_resampled = smote.fit_resample(X, y)
        
        logger.info(f"✅ 数据平衡完成: 原始样本数 {len(y)} -> 平衡后 {len(y_resampled)}")
        return X_resampled, y_resampled
        
    except ImportError:
        print("⚠️ 未安装 imbalanced-learn 库，请运行 'pip install imbalanced-learn' 以支持 SMOTE")
        return X, y
    except Exception as e:
        print(f"❌ SMOTE 处理失败: {e}")
        return X, y
