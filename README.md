# 印尼语背词

一个给中文母语的印尼语初学者用的背单词 App。

我自己在学印尼语，发现市面上的印尼语单词软件要么是给印尼人学中文做的，要么是给英语用户做的，中文母语者想背印尼语单词几乎没有顺手的工具。所以自己做了这个：5000 个高频词，每个词都有中文释义、词性和一句印尼语例句（附中文翻译），全部打包在安装包里，不联网也能用。

## 下载

去 [Releases](https://github.com/hepietou-dev/kataid/releases) 拿最新的 APK，直接装。约 44 MB，需要 Android 8.0 以上。

## 它是怎么学的

每天的任务分成若干组，默认每组 10 个词：

1. 先把这一组每个词的中文意思选对（四选一）。
2. 整组选完，再统一拼写一遍——给出中文意思和挖掉单词的例句，你把印尼语单词拼出来。
3. 小结页过一眼这组词，然后进下一组。

答错的词会回到本组末尾重考，重考几次由这个词的熟练度决定，越不熟练重复越多。

复习和新学走的是同一套流程，只是词从"该复习了"的池子里取。复习时间按艾宾浩斯遗忘曲线排（1、2、4、7、15、30 天）。熟练度完全由正确率算出来，分未学、陌生、模糊、认识、熟悉、掌握六档，在首页和统计页能看到分布。

发音是离线的，内置了 Piper 的印尼语语音模型，单词和例句都能读，不用连网。

## 想改词库的话

词库在 `kataid-data/` 里。词是我用 Python 脚本从公开语料里按词频筛出来的，释义和例句是手工写的：

- `scripts/select_5000.py`：从候选池里挑出 5000 个高频词
- `build/authored/a_01.txt` 到 `a_09.txt`：手工写的释义和例句，一行一个词，格式是 `id|释义|词性|印尼语例句|中文译文`
- `scripts/validate_authored.py`：校验每条例句里确实出现了对应的词
- `scripts/build_words5k.py`：把上面这些合并成 App 用的 `words.json`

改完词库跑 `python scripts/build_words5k.py`，结果会直接写进 `kataid-android/app/src/main/assets/words.json`。

## 想自己编译的话

```bash
cd kataid-android
./gradlew :app:assembleDebug
```

这样出来的 debug 版不需要任何额外配置，装到手机上就能用，只是包名带 `.debug` 后缀，和正式版可以并存。

要出正式签名版，得先在 `kataid-android/local.properties` 里补上这几行：

```properties
sdk.dir=你的 Android SDK 路径
kataid.storePassword=签名密码
kataid.keyAlias=签名别名
kataid.keyPassword=签名密码
```

然后 `./gradlew :app:assembleRelease`。签名用的 keystore 不在仓库里（也不该放），所以从零 clone 下来是出不了正式版的，得自己生成一个。

## 词库来源

释义参考了 CC-CPLUSDICT 和 CC-CEDICT，都是 CC BY-SA 4.0 协议，署名和协议全文在 `kataid-data/NOTICE.md` 和 `kataid-data/LICENSE`。例句是我自己写的，不是词典里现成的。

## 用到的技术

Kotlin + Jetpack Compose + Material 3，没引别的 UI 库。语音合成是 sherpa-onnx 加 Piper 的 `id_ID-news_tts-medium` 模型。音效是运行时用代码合成的，所以不占安装包体积。
