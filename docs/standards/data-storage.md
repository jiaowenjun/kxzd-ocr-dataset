# 工作区数据存储规范

本文件规定开发本仓库时的存储位置。开发机工作区的磁盘约定仍以工作区 AGENTS.md 为准。

## 路径原则

- 源码、README、格式规范和小型配置保留在仓库工作树中。
- var/、tmp/、虚拟环境、缓存、批量校验输出、解压中间目录和数据包写到移动工作卷。
- 对本仓库执行完整 checkout、批量修改原图或全量校验前，确认工作树实际位于允许存放数据文件的卷。不要在工作区限制不允许的位置下载或展开完整图像集。
- Git 对象、打包输入和输出都计入空间预算。发布单个分集时，同时估算原图、解压文件和压缩输出可能并存所需空间。

## 任务启动

将路径替换为已挂载的工作卷，先核实挂载点和剩余空间。

~~~sh
export KXZD_VOLUME=/Volumes/GujiOCR-Work
export KXZD_WORK="$KXZD_VOLUME/kxzd-ocr-dataset"
df -h "$KXZD_VOLUME"
mkdir -p "$KXZD_WORK/var" "$KXZD_WORK/tmp"
task_tmp=$(mktemp -d "$KXZD_WORK/tmp/task.XXXXXXXX")
export TMPDIR="$task_tmp" TMP="$task_tmp" TEMP="$task_tmp"
df -h "$KXZD_WORK/var" "$TMPDIR"
~~~

确认两个目录都落在预期移动卷上之后再运行导入、校验和打包。每个任务使用新的临时子目录。结束后仅清理可重建临时文件。

归档包、发布 ZIP、备份、裁片、预览、缩略图、实验数据和构建产物直接生成在移动卷。仓库中的 .gitignore 只控制 Git 跟踪，不会改变工具实际写入位置。
