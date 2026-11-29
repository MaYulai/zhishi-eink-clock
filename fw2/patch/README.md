# 知时 V2 固件（基于小智 xiaozhi-esp32）

上游：https://github.com/78/xiaozhi-esp32 ，基线提交 `92d400d6374bbe750e0a0188fa969fc4042820c2`
我们的改动（板级目录 `main/boards/zhishi-s3-eink/` + 对 `ota.cc`、`main.cc`、`CMakeLists.txt`、`Kconfig.projbuild` 等的修改）
全部在 `zhishi_xiaozhi.patch` 里。

重建：
```
git clone https://github.com/78/xiaozhi-esp32 fw2/xiaozhi
cd fw2/xiaozhi && git checkout 92d400d6374bbe750e0a0188fa969fc4042820c2 && git apply ../patch/zhishi_xiaozhi.patch
# 编译：powershell -File fw2/build.ps1（ESP-IDF 6.1，板型 zhishi-s3-eink，中文）
```
每次改完固件都要重新导出补丁：`cd fw2/xiaozhi && git commit 到本地 zhishi 分支后 git diff 92d400d6374bbe750e0a0188fa969fc4042820c2 HEAD > ../patch/zhishi_xiaozhi.patch`
