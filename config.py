"""
Web3 项目配置文件
================

核心概念说明：
- RPC URL: 区块链节点的 HTTP 接口地址，我们通过它与区块链通信
  📞 生活类比：就像给银行客服打电话，RPC URL 就是客服电话号码
     你想查余额、转账，就打这个电话让区块链网络帮你办理
  
- Ganache: 本地以太坊模拟器，启动后会自动创建 10 个测试账户，每个有 100 ETH
  🏦 生活类比：就像在家电脑上开了一个"模拟银行"，可以随便练习操作
     即使操作错了也不会损失真钱，适合新手学习和代码测试
  
- Chain ID: 区块链网络标识，Ganache 默认是 1337，以太坊主网是 1，Sepolia 测试网是 11155111
  🏷️ 生活类比：就像银行卡的前缀（比如 622 开头是工行，621 是建行）
     不同的 Chain ID 代表不同的网络，防止你把测试币转到真钱包里

使用方式：
1. 安装并启动 Ganache（下载地址：https://trufflesuite.com/ganache/）
2. 或者使用命令行版本：npm install -g ganache && ganache
3. 启动后默认监听 http://127.0.0.1:8545
"""

from web3 import Web3

# ============================================================
# 网络配置
# ============================================================

# Ganache 本地测试链 RPC 地址
# 说明：Ganache 启动后会在这个端口提供 JSON-RPC 服务
# 所有与区块链的交互（查余额、发交易、部署合约）都通过这个接口
GANACHE_URL = "http://127.0.0.1:8545"

# Chain ID - 网络标识符
# 说明：每个以太坊网络有唯一的 Chain ID，防止交易在不同网络间重放
CHAIN_ID = 1337

# ============================================================
# 测试账户配置
# ============================================================

# Ganache 启动后会打印出 10 个测试账户的地址和私钥
# 以下是 Ganache 默认的第一个和第二个账户（你启动 Ganache 后替换为实际值）
# 注意：私钥绝对不能泄露！这里仅因为是测试环境才硬编码

# 账户 1 - 发送方（模拟"你的钱包"）
ACCOUNT_1_ADDRESS = "0x90F8bf6A479f320ead074411a4B0e7944Ea8c9C1"
ACCOUNT_1_PRIVATE_KEY = "0x4f3edf983ac636a65a842ce7c78d9aa706d3b113bce9c46f30d7d21715b23b1d"

# 账户 2 - 接收方（模拟"对方钱包"）
ACCOUNT_2_ADDRESS = "0xFFcf8FDEE72ac11b5c542428B35EEF5769C409f0"
ACCOUNT_2_PRIVATE_KEY = "0x6cbed15c793ce57650b9877cf6fa156fbef513c4e6134f022a85b1ffdd59b2a1"

# ============================================================
# Gas 配置
# ============================================================

# Gas Limit: 一笔交易最多消耗的 Gas 单位数
# 说明：Gas 是以太坊的"燃料"，执行任何操作都需要消耗 Gas
# 简单转账固定消耗 21000 Gas，合约调用消耗更多
GAS_LIMIT = 3000000

# Gas Price: 每单位 Gas 的价格（单位：Wei）
# 说明：1 ETH = 10^18 Wei，Gas Price 越高交易被打包越快
# 在本地测试网中这个值不太重要，但在主网中直接影响交易费用
GAS_PRICE = Web3.to_wei(20, "gwei")  # 20 Gwei = 20 * 10^9 Wei

# 🚗 Gas 的通俗理解（小白必看）：
# - Gas = 汽车加油的"油"：区块链上的每一步操作都要"烧油"
# - Gas Price = 油价：每升油的价格，价格越高矿工越愿意优先打包你的交易
# - Gas Limit = 油箱容量：你最多愿意加多少油
# - 实际手续费 = Gas Price × 实际消耗的 Gas
# 
# 💡 生活类比：
#   就像开车去加油站：
#   - Gas Limit 是你告诉加油员"最多给我加 300 万单位的油"
#   - Gas Price 是现在油价"每单位油 20 Gwei"
#   - 实际上如果只跑了趟超市，可能只消耗 21000 单位的油
#   - 最终收费 = 21000 × 20 Gwei


def get_web3_instance():
    """
    创建并返回 Web3 实例（与区块链的连接）

    Web3 实例是与区块链交互的入口：
    - w3.eth.get_balance()  查余额
    - w3.eth.send_raw_transaction()  发送交易
    - w3.eth.contract()  交互合约

    📞 小白理解：
    这就像给你的手机安装了一个"区块链 App"，通过这个 App 可以：
    - 查询银行余额（get_balance）
    - 给别人转账（send_raw_transaction）
    - 使用智能合约服务（contract）

    Returns:
        Web3: 已连接到 Ganache 的 Web3 实例
    """
    # HTTPProvider: 通过 HTTP 协议连接到以太坊节点
    # 还有 WebsocketProvider（实时推送）和 IPCProvider（本地进程通信）
    # 📞 小白理解：HTTPProvider 就像用电话拨号连接银行客服
    web3_instance = Web3(Web3.HTTPProvider(GANACHE_URL))
    return web3_instance
