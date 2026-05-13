"""
账户管理模块
===========

核心概念：
---------
1. 以太坊账户由一对密钥组成：
   - 私钥（Private Key）：256位随机数，用于签名交易，证明"这笔交易是我发起的"
     🔐 生活类比：私钥就像你家保险箱的密码，只有知道密码的人才能打开保险箱取钱
   
   - 公钥（Public Key）：由私钥通过椭圆曲线算法（secp256k1）推导出来
   
   - 地址（Address）：公钥经 Keccak-256 哈希后取最后 20 字节，加 0x 前缀
     💳 生活类比：地址就像你的银行卡号，别人转账时需要知道这个号码

2. 关键理解：
   - 私钥 → 可推导出公钥 → 可推导出地址（单向不可逆）
   - 谁掌握私钥，谁就拥有该地址下的所有资产
   - 创建钱包 = 生成一个随机私钥（不需要联网，不需要注册）
     🏠 小白理解：就像你在家里自己写了个银行账号和密码
        不需要去银行开户，不需要任何机构批准，完全由你自己创造！

3. 余额单位：
   - 1 ETH = 10^18 Wei（Wei 是最小单位）
     💰 生活类比：ETH 就像"元"，Wei 就比"分"还小 1000 万倍的最小单位
        1 ETH = 1000000000000000000 Wei（18 个零）
   - 1 ETH = 10^9 Gwei（Gas Price 常用单位）
     💡 就像人民币有"元、角、分"，以太坊有"ETH、Gwei、Wei"
"""

from eth_account import Account
from web3 import Web3

from config import get_web3_instance, ACCOUNT_1_ADDRESS, ACCOUNT_1_PRIVATE_KEY


def create_new_account():
    """
    创建一个全新的以太坊账户

    流程说明：
    1. 生成一个随机的 256 位私钥
    2. 通过椭圆曲线算法推导出公钥
    3. 对公钥哈希取后 20 字节得到地址

    注意：创建账户完全在本地完成，无需联网！
    这就是区块链的去中心化特性 —— 你不需要任何机构帮你"开户"
    
    🏠 小白理解：
    创建钱包就像自己在家里写了个"银行账号"和"保险箱密码"：
    - 不需要去银行排队
    - 不需要填写任何申请表
    - 不需要身份证
    - 电脑自己随机生成一个私钥，这就是你的钱包！
    
    这就是为什么叫"去中心化" —— 你的钱包完全属于你自己，
    不受任何银行、政府、公司的控制。只要记住私钥，就永远有钱！

    Returns:
        dict: 包含 address（地址）和 private_key（私钥）的字典
    """
    # Account.create() 内部使用密码学安全的随机数生成器
    # 🎲 小白理解：就像电脑掷骰子，随机生成一个超级长的密码
    new_account = Account.create()

    account_info = {
        "address": new_account.address,
        "private_key": new_account.key.hex(),  # 私钥转为十六进制字符串
    }

    print("=" * 60)
    print("🆕 创建新账户成功！")
    print(f"   地址（Address）: {account_info['address']}")
    print(f"   私钥（Private Key）: {account_info['private_key']}")
    print("=" * 60)
    print("⚠️  请务必妥善保管私钥！丢失私钥 = 永久丢失资产！")
    print()

    return account_info


def get_balance(address=None):
    """
    查询指定地址的 ETH 余额

    原理说明：
    - 区块链上每个地址的余额是通过遍历所有相关交易计算出来的
    - 实际上节点会维护一个"状态树"来快速查询余额
    - 调用 eth_getBalance RPC 方法，节点返回最新区块时该地址的余额
    
    💰 小白理解：
    就像查询银行卡余额：
    - ETH 是"元"，Wei 是比"分"还小的最小单位
    - 1 ETH = 1000000000000000000 Wei（18个零）
    - 就像 1 元 = 100 分，但以太坊的单位换算更大
    - 查询时会同时返回 Wei 和 ETH 两个单位，方便你看

    Args:
        address: 要查询的地址，默认使用配置中的 ACCOUNT_1_ADDRESS

    Returns:
        dict: 包含 wei（Wei单位余额）和 ether（ETH单位余额）
    """
    if address is None:
        address = ACCOUNT_1_ADDRESS

    # 获取 Web3 连接实例
    web3 = get_web3_instance()

    # 确保地址格式正确（校验和地址，大小写混合）
    checksum_address = Web3.to_checksum_address(address)

    # 调用节点查询余额（返回值单位为 Wei）
    balance_wei = web3.eth.get_balance(checksum_address)

    # 将 Wei 转换为 ETH（除以 10^18）
    balance_ether = Web3.from_wei(balance_wei, "ether")

    print(f"💰 账户余额查询")
    print(f"   地址: {checksum_address}")
    print(f"   余额: {balance_ether} ETH")
    print(f"   余额: {balance_wei} Wei")
    print()

    return {
        "wei": balance_wei,
        "ether": float(balance_ether),
    }


def get_nonce(address=None):
    """
    查询账户的 nonce 值

    什么是 Nonce？
    - Nonce = 该地址已发送的交易总数（从 0 开始）
    - 每发送一笔交易，nonce 自动 +1
    - 作用：防止交易重放攻击（同一笔交易不能执行两次）
    - 发送新交易时必须指定正确的 nonce，否则交易会失败
    
    📦 小白理解：Nonce 就像快递取件码
    - 你发第一笔交易，取件码是 0
    - 你发第二笔交易，取件码是 1
    - 你发第三笔交易，取件码是 2
    - ...以此类推
    
    为什么需要取件码？
    就像你把快递寄出去，必须按顺序排队：
    - 如果你的第 3 个快递（nonce=2）到了，但第 1 个（nonce=0）还没到
    - 快递员就会说"前面还有快递没处理，这个先放着"
    - 这样就能保证交易按顺序执行，不会乱套

    例如：
    - 你从未发过交易 → nonce = 0
    - 你发过 5 笔交易 → 下一笔交易的 nonce = 5

    Args:
        address: 要查询的地址，默认使用 ACCOUNT_1_ADDRESS

    Returns:
        int: 当前 nonce 值（即下一笔交易应该使用的 nonce）
    """
    if address is None:
        address = ACCOUNT_1_ADDRESS

    web3 = get_web3_instance()
    checksum_address = Web3.to_checksum_address(address)

    # get_transaction_count 返回该地址已发送的交易数量
    nonce = web3.eth.get_transaction_count(checksum_address)

    print(f"🔢 Nonce 查询")
    print(f"   地址: {checksum_address}")
    print(f"   Nonce: {nonce}（该账户已发送 {nonce} 笔交易）")
    print()

    return nonce


def get_account_from_private_key(private_key=None):
    """
    从私钥恢复账户（导入钱包）

    场景说明：
    - 当你在新设备上想使用已有钱包时，只需导入私钥
    - 这就是为什么"助记词"和"私钥"如此重要 —— 它们是恢复钱包的唯一凭证

    Args:
        private_key: 私钥字符串，默认使用配置中的 ACCOUNT_1_PRIVATE_KEY

    Returns:
        Account: 恢复的账户对象
    """
    if private_key is None:
        private_key = ACCOUNT_1_PRIVATE_KEY

    # 从私钥推导出完整的账户信息（包括地址）
    account = Account.from_key(private_key)

    print(f"🔑 从私钥恢复账户")
    print(f"   私钥: {private_key[:10]}...（已隐藏）")
    print(f"   地址: {account.address}")
    print()

    return account


# ============================================================
# 直接运行本文件时的演示
# ============================================================
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("       📱 以太坊账户管理演示")
    print("=" * 60 + "\n")

    # 演示 1：创建新账户
    print("【演示 1】创建新账户")
    new_account = create_new_account()

    # 演示 2：从私钥恢复账户
    print("【演示 2】从私钥恢复账户")
    recovered = get_account_from_private_key()

    # 演示 3：查询余额
    print("【演示 3】查询余额")
    balance = get_balance()

    # 演示 4：查询 nonce
    print("【演示 4】查询 Nonce")
    nonce = get_nonce()
