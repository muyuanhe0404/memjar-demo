# Memjar 演示版

在沙箱里启动：

    python3 memjar.py

监听 0.0.0.0:8000。只要 Python 3，不用装任何依赖；数据库 memjar.db 第一次启动时自动建在同一个文件夹。

site/ 是文档页（Quickstart、API、FAQ 等，从 memjar.online 拷下来，站内链接改成了相对地址）。

和线上版的区别：去掉了“只接受公司边缘机器连接”的限制，默认端口改成 8000。不带线上数据库，不带任何密钥。

blaxel：    

    git clone https://github.com/muyuanhe0404/memjar-demo.git
    cd memjar-demo
    nohup python3 memjar.py > memjar.log 2>&1 &
    
