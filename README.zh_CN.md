[English](README.md) | 简体中文

# SoulEngine 文档

SoulEngine 文档站点的源码：一个 MkDocs 工程，两种语言（英文 / 简体中文），每种语言 11 个专题、76 个页面，用 Material for MkDocs 构建并发布到 GitHub Pages。

- **在线：** https://anskiyyrenew.github.io/SoulEngine-Documentation/
- **离线：** 同一份源码会被导出为 `Documentation/`，随 `love2d-undertale-template` 游戏仓库一起分发。

## 快速开始

需要 Python 3.11 或更高版本，依赖固定在 `requirements.txt`：

```bash
pip install -r requirements.txt

mkdocs serve            # http://127.0.0.1:8000，改动即时刷新
mkdocs build            # 生成静态站点到 ./site
mkdocs build --strict   # CI 用的命令：出现任何警告都算失败
python check_md_lists.py   # CI 也会跑：检查列表缩进导致的阅读顺序错乱
```

发布只依赖 `mkdocs.yml`。推送到默认分支会触发 `.github/workflows/pages.yml`（安装依赖 → 列表检查 → `mkdocs build --strict` → 上传 → 部署）；PR 只执行到构建为止。

## 目录结构

```
.
├─ mkdocs.yml              # 主题、Markdown 扩展、插件、多语言配置
├─ requirements.txt        # 固定版本的构建依赖
├─ hooks.py                # 去掉导航里多余的 “zh CN” 外层
├─ docs/
│  ├─ en/                  # 英文页面 —— 默认语言，位于站点根目录
│  ├─ zh_CN/               # 简体中文页面 —— 位于 /zh_CN/
│  ├─ background/          # 明暗两套页面背景图
│  └─ css/custom.css       # 主题样式覆盖
├─ check_md_lists.py       # 列表缩进错乱时让构建失败
└─ .github/workflows/pages.yml
```

两个语言目录的层级完全一致：

```
docs/<语言>/
├─ index.md                # 首页
├─ 000_before/             # .pages + index.md + 子页面
├─ 010_quick_start/
├─ …                       # 共 11 个专题
└─ 100_export/
```

## 新增与修改页面

- **两种语言都要有，缺一不发。** `docs/zh_CN/` 是撰写基准，`docs/en/` 按相同相对路径镜像（`docs/zh_CN/020_basic/080_mask.md` ↔ `docs/en/020_basic/080_mask.md`）。先写中文，再写对应英文。
- **专题文件夹**命名为 `NNN_english_slug`。数字前缀只决定侧边栏顺序，本身不会显示。
- 每个专题文件夹需要两个文件：
  - `.pages` —— 侧边栏显示名，只有一行，注意冒号后的空格：
    ```yaml
    title: 快速上手
    ```
  - `index.md` —— 专题落地页。开启 `navigation.indexes` 后，点专题标题会直接进入此页。
- **页面文件名**为 `NNN_slug.md`。侧边栏标题取正文第一个 `# H1`，需要自定义就写 front matter：
  ```markdown
  ---
  title: 我的页面
  ---
  ```
- 直接放在 `docs/<语言>/` 下、不属于任何专题的 md 会成为顶层导航项。不要在 `docs/` 根目录放 `index.md`，会和语言目录冲突。
- 漏写 `.pages` 不会报错，但侧边栏会露出原始文件夹名（如 `020 basic`）。
- **参数子列表**容易踩坑：跟在子列表后面、缩进到子列表层级（条目在 4 空格、段落写成 8 空格）的段落会被并进最后一个 `<li>`，Python-Markdown 随后会把该条目自己的那句话排到子项**之后**。这类段落请与条目本体同缩进，推送前跑一次 `check_md_lists.py`。

## 图标

图标取自主题内置的 Material Design 图标集，不需要下载，也不需要额外配置。

- **侧边栏：** 在 front matter 里写 `icon:`，最常用于专题的 `index.md`，用来装饰专题标题：
  ```markdown
  ---
  title: 战斗系统
  icon: material/sword-cross
  ---
  ```
- **正文：** 直接写 `:material-图标名:` 短码，由 `pymdownx.emoji` 与 `attr_list` 提供：
  ```markdown
  :material-wrench: 需要结合额外软件，例如 Tiled
  ```
- **文档里在用的图例：** `:material-wrench:` 需要额外软件，`:material-update:` 较上次版本有更新，`:material-hard-hat:` 专题尚在施工中。

图标名可在 [pictogrammers.com/library/mdi](https://pictogrammers.com/library/mdi/) 查询；front matter 里的 `material/<名称>` 与正文里的 `:material-<名称>:` 是同一个图标。

## 构建流程说明

- **`mkdocs-static-i18n`（`docs_structure: folder`）** 按语言各构建一次：`en` 在根目录，`zh_CN` 在 `/zh_CN/`。两种语言各有独立的侧边栏与搜索索引。
- **`theme.language: zh`** 专为 `zh_CN` 设置 —— Material 没有 `zh_CN` 这个键（只有 `zh`、`zh-Hant`、`zh-TW`），所以目录名保持 `zh_CN`，界面文案取 `zh`。
- **`search.lang: [zh, en]`** 让中文通过 jieba 分词。
- **`awesome-pages`** 读取各处的 `.pages`。配置里**故意没有 `nav:`**，侧边栏就是目录结构本身。
- **`hooks.py`** 去掉 i18n 插件给下划线语言残留的顶层 “zh CN” 分组。语言列表从 `mkdocs.yml` 读取，新增语言不必改这个文件。
- **`exclude_docs: zh/`** 是给旧的 `docs/zh/` 中文目录留的兜底，防止本地残留副本混进任一语言的侧边栏。

## 离线构建

游戏模板里那一份，是本工程按 `file://` 打开的形态构建的：

```bash
mkdocs build -f mkdocs_offline.yml -d site_offline --clean
```

与 `mkdocs.yml` 只有两处不同，两处都关键：

```yaml
site_url: ""              # 链接变为相对路径，语言切换按钮在本地也能用
use_directory_urls: false # 链接指向具体的 .html 文件，而非目录
```

这样 `site_offline/index.html` 与 `site_offline/zh_CN/index.html` 双击即可打开，正文链接、图片、搜索结果都能用，整个目录也能直接复制进游戏仓库作为 `Documentation/`。`mkdocs_offline.yml` 是本地辅助配置、不受版本管理，复制 `mkdocs.yml` 后改上面两行即可重建。

## 备注

- `site/` 与 `site_offline/` 都是构建产物，已被 git 忽略。
- `docs/js/code-copy.js` 是主题自带 `content.code.copy` 之前的旧脚本，现在已经没有页面加载它。
- 在线站点与离线副本是同一份源码的两套导出：发布用 `mkdocs.yml`，分发用 `mkdocs_offline.yml`。
