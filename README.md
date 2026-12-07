# kataid

面向中文母语初学者的印尼语背单词 Android 应用。5000 个高频词、内置离线语音，全部内容随安装包分发，运行时不联网。

## 概述

| 项目 | 说明 |
| --- | --- |
| 词库规模 | 5000 词，101 个单元 |
| 单元划分 | 前 11 个单元为入门主题（问候、数字、饮食等），其余按词频排序，每单元 50 词 |
| 词条内容 | 印尼语词、中文释义、词性、印尼语例句、例句中文译文 |
| 语音 | Piper `id_ID-news_tts-medium`（int8），经 sherpa-onnx 离线推理 |
| 安装包 | 约 44 MB，minSdk 26 / targetSdk 37 |
| 权限 | 不申请任何权限 |

例句为人工编写，非词典原文，长度控制在 4–12 词。

## 功能

**学习流程**

每日任务按组划分，每组词数可配置（5/10/15/20，默认 10）。每组包含两个阶段：

1. **选择释义**：逐词四选一。
2. **拼写**：整组释义全部选完后进入，给出中文释义与挖空例句，需完整拼出印尼语单词。

阶段完成后显示本组小结，随后进入下一组。复习模式流程相同，词源来自复习池。

**间隔重复**

- 复习间隔 1 / 2 / 4 / 7 / 15 / 30 天，答对升级，答错重置并于次日重出。
- 答错的词追加到当前阶段队列末尾重考，重考次数由熟练度决定（1–3 次）。

**熟练度**

依据正确率分为未学、陌生、模糊、认识、熟悉、掌握六档：

- 正确率低于 80% 的词常驻复习池；其余仅在间隔到期时出现。
- 正确率越低，答错后在本组末尾重出的次数越多。

**其他**

- 单词本：全部 / 错词 / 不熟三个标签，支持搜索，可单独播放单词与例句发音。
- 统计：连续打卡、今日新学与复习数、正确率、近 7 天题量、熟练度分布。
- 反馈：选项按压缩放与颜色过渡；点击、答对、答错、组完成均有合成音效与震动，可分别关闭。
- 设置：每日新词上限、每组单词数、每日复习上限、自动朗读、音效、震动、清空学习进度。

## 构建

环境：JDK 17、Android SDK（compileSdk 37 / API 37.1）。

**Debug**

```bash
cd kataid-android
./gradlew :app:assembleDebug
```

无需签名配置，产物包名带 `.debug` 后缀，可与正式版并存安装。

**Release**

在 `kataid-android/local.properties` 中配置：

```properties
sdk.dir=<Android SDK 路径>
kataid.storePassword=<keystore 密码>
kataid.keyAlias=<密钥别名>
kataid.keyPassword=<密钥密码>
```

```bash
./gradlew :app:assembleRelease
```

签名密钥需自行生成并置于 `kataid-android/keystore/kataid.jks`。该文件未纳入版本控制，仓库不包含可用的签名凭据。

## 目录结构

```
kataid-android/                     Android 工程
  app/src/main/java/com/hepietou/kataid/
    MainActivity.kt                 入口与导航
    Model.kt                        词库加载
    Store.kt                        进度持久化、间隔重复与熟练度
    Screens.kt                      首页与答题流程
    Screens2.kt                     单词本、统计、设置
    Speaker.kt                      离线语音合成
    Sfx.kt                          合成音效
  app/src/main/assets/
    words.json                      5000 词词库
    tts/                            Piper 模型与 espeak-ng 数据
kataid-data/                        词库构建管线
  scripts/                          Python 脚本
  build/authored/                   人工编写的释义与例句
  build/l1/                         入门单元词表
  NOTICE.md / LICENSE               词库来源署名与协议
```

## 词库管线

1. `build_candidates5k.py`：由印尼语词频表与 CC-CPLUSDICT 反向索引构建候选池。
2. `select_5000.py`：过滤专有名词、英语词与黏着形式，选出 5000 词。
3. `prep_batches.py`：剔除已由入门单元覆盖的词，生成待编写清单 `build/authored/list.txt`。
4. 人工编写 `build/authored/a_*.txt`，每行 `id|释义|词性|印尼语例句|中文译文`。
5. `validate_authored.py`：校验 id 存在于清单、释义含中文、词性合法、例句首字母大写且以句末标点结尾、例句中包含该词（拼写阶段依赖此项挖空）。
6. `pick_spares.py`：从候选池中取出未入选的词，用于补齐被剔除的词条。
7. `build_words5k.py`：合并入门单元、已编写词条与补位词，输出 `words.json`。

说明：脚本内路径为本地绝对路径，且原始语料（`kataid-data/raw/`）未纳入版本控制。克隆后需自行下载语料并调整路径，管线才能运行。已编写完成的词条与最终词库本身可直接使用。

## 技术栈

- Kotlin + Jetpack Compose + Material 3，未引入其他 UI 库
- AGP 9.4.0（内置 Kotlin 支持）、Gradle 9.7.1
- sherpa-onnx 1.13.8（静态链接 onnxruntime）+ Piper VITS 模型
- R8 代码压缩与资源收缩
- 音效在运行时以代码合成，不占用安装包体积

## 许可与署名

词库释义参考 CC-CPLUSDICT 与 CC-CEDICT，均采用 CC BY-SA 4.0，署名与协议全文见 `kataid-data/NOTICE.md` 与 `kataid-data/LICENSE`。例句为本项目原创。

本仓库的代码部分未指定许可。
