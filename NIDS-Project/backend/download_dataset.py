"""
NSL-KDD数据集下载工具
自动下载网络入侵检测数据集
"""

import os
import urllib.request
import logging
import subprocess
import sys
import zipfile
import shutil
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# NSL-KDD数据集URL（使用GitHub镜像）
DATASET_URLS = {
    'train': 'https://raw.githubusercontent.com/defcom17/NSL_KDD/master/KDDTrain%2B.txt',
    'test': 'https://raw.githubusercontent.com/defcom17/NSL_KDD/master/KDDTest%2B.txt',
    'columns': 'https://raw.githubusercontent.com/defcom17/NSL_KDD/master/Field%20Names.txt'
}

DATASET_DIR = 'dataset'
CICIDS_DIR = os.path.join(DATASET_DIR, 'CICIDS2017')
KAGGLE_DATASET = 'cicdataset/cicids2017'

def download_file(url, filename):
    """下载文件"""
    filepath = os.path.join(DATASET_DIR, filename)

    if os.path.exists(filepath):
        logger.info(f"文件已存在: {filename}")
        return filepath

    try:
        logger.info(f"正在下载: {filename}")
        urllib.request.urlretrieve(url, filepath)
        logger.info(f"下载完成: {filename}")
        return filepath
    except Exception as e:
        logger.error(f"下载失败 {filename}: {e}")
        raise

def download_nsl_kdd():
    """下载NSL-KDD数据集"""
    # 创建数据集目录
    os.makedirs(DATASET_DIR, exist_ok=True)

    logger.info("="*50)
    logger.info("开始下载NSL-KDD数据集")
    logger.info("="*50)

    # 下载训练集
    train_file = download_file(DATASET_URLS['train'], 'KDDTrain+.txt')

    # 下载测试集
    test_file = download_file(DATASET_URLS['test'], 'KDDTest+.txt')

    # 下载列名（可选）
    try:
        columns_file = download_file(DATASET_URLS['columns'], 'columns.txt')
    except Exception as e:
        logger.warning(f"列名文件下载失败（可选文件）: {e}")
        columns_file = None

    logger.info("="*50)
    logger.info("数据集下载完成！")
    logger.info(f"训练集: {train_file}")
    logger.info(f"测试集: {test_file}")
    if columns_file:
        logger.info(f"列名: {columns_file}")
    logger.info("="*50)

    return train_file, test_file, columns_file

def _run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stdout.strip())
    return r.stdout.strip()

def download_cicids2017():
    os.makedirs(CICIDS_DIR, exist_ok=True)
    logger.info("="*50)
    logger.info("开始下载CICIDS2017数据集")
    logger.info("="*50)
    try:
        zip_path = os.path.join(CICIDS_DIR, "cicids2017.zip")
        if not os.path.exists(zip_path):
            _run([sys.executable, "-m", "kaggle", "datasets", "download", "-d", KAGGLE_DATASET, "-p", CICIDS_DIR, "-o"])
        else:
            logger.info("数据集包已存在")
        main_zip = None
        for name in os.listdir(CICIDS_DIR):
            if name.lower().endswith(".zip") and name.lower() != "machinelearningcsv.zip" and name.lower() != "generatedlabelledflows.zip":
                main_zip = os.path.join(CICIDS_DIR, name)
                break
        if main_zip:
            with zipfile.ZipFile(main_zip, "r") as zf:
                zf.extractall(CICIDS_DIR)
        ml_zip = os.path.join(CICIDS_DIR, "MachineLearningCSV.zip")
        glf_zip = os.path.join(CICIDS_DIR, "GeneratedLabelledFlows.zip")
        ml_dir = os.path.join(CICIDS_DIR, "MachineLearningCSV")
        glf_dir = os.path.join(CICIDS_DIR, "GeneratedLabelledFlows")
        if os.path.exists(ml_zip):
            if os.path.exists(ml_dir):
                shutil.rmtree(ml_dir)
            os.makedirs(ml_dir, exist_ok=True)
            with zipfile.ZipFile(ml_zip, "r") as zf:
                zf.extractall(ml_dir)
        if os.path.exists(glf_zip):
            if os.path.exists(glf_dir):
                shutil.rmtree(glf_dir)
            os.makedirs(glf_dir, exist_ok=True)
            with zipfile.ZipFile(glf_zip, "r") as zf:
                zf.extractall(glf_dir)
        outputs = {
            "root": CICIDS_DIR,
            "machine_learning_csv": ml_dir if os.path.isdir(ml_dir) else None,
            "generated_labelled_flows": glf_dir if os.path.isdir(glf_dir) else None
        }
        logger.info("="*50)
        logger.info("CICIDS2017下载与解压完成")
        logger.info(str(outputs))
        logger.info("="*50)
        return outputs
    except Exception as e:
        logger.error(f"CICIDS2017下载失败: {e}")
        logger.error("若无法使用Kaggle CLI，请手动下载MachineLearningCSV.zip与GeneratedLabelledFlows.zip到dataset/CICIDS2017后重试")
        raise

def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def verify_cicids2017():
    os.makedirs(CICIDS_DIR, exist_ok=True)
    checks = []
    for name in os.listdir(CICIDS_DIR):
        if name.lower().endswith(".md5"):
            md5_file = os.path.join(CICIDS_DIR, name)
            with open(md5_file, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    s = line.strip()
                    if not s:
                        continue
                    parts = s.replace("*", " ").split()
                    if len(parts) >= 2:
                        expected = parts[0].lower()
                        target = parts[-1]
                        target_path = os.path.join(CICIDS_DIR, target)
                        if os.path.exists(target_path):
                            actual = _md5(target_path)
                            ok = actual.lower() == expected
                            checks.append((target, ok))
    return checks

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1].lower() == "cicids2017":
        download_cicids2017()
    else:
        download_nsl_kdd()
