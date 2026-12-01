---
title: 入门优先
icon: material/information-variant-circle-outline
---

本专题覆盖使用 `SoulEngine` 之前的准备工作：环境配置、前置要求与 Lua 速成。

文档按专题组织，可根据自身角色与进度选择入口。

---

## 按角色选择入口

!!! tip "不同工作人员的阅读路径"
    **翻译人员**：完成 [环境配置](./000_download.md) 后（需要游戏能以 SoulEngine 运行），可跳转至 [本地化](../080_l10n/index.md) 专题。

    **初次接触游戏开发**：按下方的学习路径顺序阅读，或按需查阅。

    **参与 Overworld 制作的成员**：安装完成后跳转至 [Overworld 主世界系统](../040_overworld/index.md) 专题。

    **仅需了解文档结构**：可自由浏览各专题。

---

## 专题一览

| 专题 | 内容 |
|---|---|
| **入门优先**（本专题） | 环境配置、开发前的准备、Lua 速成 |
| [**快速上手**](../010_quick_start/index.md) | 从安装完成到做出第一个回合 / 第一张地图的完整流程 |
| [**基础开发**](../020_basic/index.md) | 配置、场景、贴图、打字机、图层、音频、全局变量、屏幕、遮罩、边框、Tween、Game 区、游戏逻辑 |
| [**战斗系统**](../030_battle_system/index.md) | 战斗初始化、战斗框、玩家与灵魂、攻击、敌人回合、弹幕、战斗场景 |
| [**Overworld 主世界系统**](../040_overworld/index.md) | 地图、STI 与图块、角色、交互与对话、菜单、遇敌、商店 |
| [**高阶开发**](../050_intermediate/index.md) | JSON 库、ShaderToy、着色器、碰撞库、数学教程 |
| [**与LOVE开发**](../060_with_love/index.md) | 直接使用 LÖVE 原生 API :material-hard-hat: |
| [**辅助开发**](../070_develop/index.md) | 工具场景与开发辅助 :material-hard-hat: |
| [**本地化**](../080_l10n/index.md) | 语言文件怎么放、查词与替换 |
| [**网络开发**](../090_network/index.md) | GameJolt、Discord Rich Presence、sock 联机 |
| [**导出与发布**](../100_export/index.md) | 打包成 exe / APK / 网页，以及发布前的检查清单 |

!!! note "图标含义"
    页面标题旁的 :material-wrench: / :material-update: / :material-hard-hat: 图标分别表示需要额外软件、较上次版本有更新、专题施工中。<br>
    完整说明见[首页](../index.md)。

---

## 学习路径

[基础开发](../020_basic/index.md)专题为查阅用途，不适合顺序通读。建议按以下顺序阅读：

1. [环境配置](./000_download.md) —— 安装 LÖVE 与引擎，并可用编辑器打开项目。
2. [开发之前](./010_getready.md) —— 硬件、操作系统、数学等前置要求。
3. [Lua 教程](./020_lua.md) —— 未接触过 Lua 时应先阅读，其中包含与直觉不符的语言行为。
4. [**快速上手**](../010_quick_start/index.md) —— 从此处开始实际操作，按步骤完成第一个回合与地图。

此后按需求查阅：战斗相关内容见[战斗系统](../030_battle_system/index.md)，地图与 NPC 见 [Overworld](../040_overworld/index.md)，复杂数学与着色器见[高阶开发](../050_intermediate/index.md)。

发布流程见[导出与发布](../100_export/index.md)。

---

***完成上述准备后，可进入下一页。***
