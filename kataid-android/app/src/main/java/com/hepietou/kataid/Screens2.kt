package com.hepietou.kataid

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
private fun ToggleRow(label: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(label)
        Switch(checked = checked, onCheckedChange = onChange)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WordbookScreen(state: AppState, onDone: () -> Unit) {
    var tab by remember { mutableStateOf(0) }
    var query by remember { mutableStateOf("") }
    var detailId by remember { mutableStateOf(-1) }

    val wrongSet = remember(state.tick) { state.progress.wrongIds().toSet() }
    val weakSet = remember(state.tick) {
        state.progress.states.filter { Srs.proficiency(it.value).stars < 3 }.keys.toSet()
    }
    val list = remember(state.tick, tab, query) {
        val base = when (tab) {
            1 -> WordDb.all.filter { it.id in wrongSet }
            2 -> WordDb.all.filter { it.id in weakSet }
            else -> WordDb.all
        }
        val q = query.trim()
        if (q.isEmpty()) base else base.filter { it.w.contains(q, true) || it.z.contains(q) }
    }

    Scaffold(topBar = {
        TopAppBar(
            title = { Text("单词本") },
            navigationIcon = { TextButton(onClick = onDone) { Text("返回") } }
        )
    }) { inner ->
        Column(modifier = Modifier.padding(inner).fillMaxSize()) {
            TabRow(selectedTabIndex = tab) {
                Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("全部 ${WordDb.all.size}") })
                Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("错词 ${wrongSet.size}") })
                Tab(selected = tab == 2, onClick = { tab = 2 }, text = { Text("不熟 ${weakSet.size}") })
            }
            OutlinedTextField(
                value = query,
                onValueChange = { query = it },
                label = { Text("搜索印尼语或中文") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)
            )
            if (list.isEmpty()) {
                Text(
                    if (tab == 0) "没有匹配的单词" else "这里还没有单词",
                    modifier = Modifier.padding(16.dp),
                    style = MaterialTheme.typography.bodyMedium
                )
            }
            LazyColumn(modifier = Modifier.fillMaxSize()) {
                items(list, key = { it.id }) { word ->
                    val prof = state.progress.proficiencyOf(word.id)
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickable { detailId = word.id }
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(word.w, fontSize = 18.sp, fontWeight = FontWeight.Medium)
                            Text(
                                if (word.p.isNotEmpty())
                                    "${POS_LABEL[word.p] ?: word.p} · ${word.z}"
                                else word.z,
                                style = MaterialTheme.typography.bodySmall
                            )
                        }
                        Text(prof.label, style = MaterialTheme.typography.bodySmall)
                    }
                    HorizontalDivider()
                }
            }
        }
    }

    val detail = WordDb.byId(detailId)
    if (detail != null) {
        val prof = state.progress.proficiencyOf(detail.id)
        AlertDialog(
            onDismissRequest = { detailId = -1 },
            confirmButton = {
                TextButton(onClick = { detailId = -1 }) { Text("关闭") }
            },
            title = { Text(detail.w) },
            text = {
                Column(
                    modifier = Modifier.verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Text(
                        if (detail.p.isNotEmpty())
                            "${POS_LABEL[detail.p] ?: detail.p} · ${detail.z}"
                        else detail.z,
                        style = MaterialTheme.typography.titleMedium
                    )
                    Text("熟练度：${prof.label}", style = MaterialTheme.typography.bodySmall)
                    Text(detail.e)
                    Text(detail.ez, style = MaterialTheme.typography.bodySmall)
                    if (detail.note.isNotEmpty()) {
                        Text("提示：${detail.note}", style = MaterialTheme.typography.bodySmall)
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        TextButton(onClick = { state.speaker.speak(detail.w) }) { Text("🔊 单词") }
                        TextButton(onClick = { state.speaker.speak(detail.e) }) { Text("🔊 例句") }
                    }
                }
            }
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun StatsScreen(state: AppState, onDone: () -> Unit) {
    val tick = state.tick
    val today = remember(tick) { state.progress.todayStat() }
    val streak = remember(tick) { state.progress.streak() }
    val learned = remember(tick) { state.progress.learnedCount() }
    val mastered = remember(tick) { state.progress.masteredCount() }
    val wrongCount = remember(tick) { state.progress.wrongIds().size }
    val counts = remember(tick) { state.progress.proficiencyCounts() }

    val week = remember(tick) {
        val now = System.currentTimeMillis()
        (6 downTo 0).map { i ->
            val t = now - i * 86_400_000L
            val key = state.progress.dayKey(t)
            key to (state.progress.days[key]?.total ?: 0)
        }
    }
    val maxTotal = week.maxOf { it.second }.coerceAtLeast(1)
    val accuracy = if (today.total == 0) 0 else today.correct * 100 / today.total

    Scaffold(topBar = {
        TopAppBar(
            title = { Text("学习统计") },
            navigationIcon = { TextButton(onClick = onDone) { Text("返回") } }
        )
    }) { inner ->
        Column(
            modifier = Modifier
                .padding(inner)
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("今日", style = MaterialTheme.typography.titleMedium)
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceAround
                    ) {
                        StatCell("新学", "${today.newCount}")
                        StatCell("复习", "${today.reviewCount}")
                        StatCell("正确率", "$accuracy%")
                    }
                    Text("连续打卡 $streak 天", style = MaterialTheme.typography.bodySmall)
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("最近 7 天", style = MaterialTheme.typography.titleMedium)
                    Row(
                        modifier = Modifier.fillMaxWidth().height(150.dp),
                        verticalAlignment = Alignment.Bottom,
                        horizontalArrangement = Arrangement.SpaceEvenly
                    ) {
                        week.forEach { (key, total) ->
                            Column(
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.Bottom
                            ) {
                                Text("$total", style = MaterialTheme.typography.bodySmall)
                                Box(
                                    modifier = Modifier
                                        .width(24.dp)
                                        .height((100f * total / maxTotal).dp)
                                        .clip(RoundedCornerShape(topStart = 6.dp, topEnd = 6.dp))
                                        .background(MaterialTheme.colorScheme.primary)
                                )
                                Text(key.substring(8), style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("熟练度分布", style = MaterialTheme.typography.titleMedium)
                    ProficiencyBar(counts, WordDb.all.size)
                    Text("未学 ${counts[Proficiency.NEW] ?: 0} 词", style = MaterialTheme.typography.bodySmall)
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("总览", style = MaterialTheme.typography.titleMedium)
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceAround
                    ) {
                        StatCell("已学", "$learned")
                        StatCell("已掌握", "$mastered")
                        StatCell("错词", "$wrongCount")
                    }
                    Text("词库共 ${WordDb.all.size} 词", style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(state: AppState, onDone: () -> Unit) {
    var dailyNew by remember { mutableStateOf(state.settings.dailyNew) }
    var dailyReview by remember { mutableStateOf(state.settings.dailyReview) }
    var groupSize by remember { mutableStateOf(state.settings.groupSize) }
    var autoSpeak by remember { mutableStateOf(state.settings.autoSpeak) }
    var sound by remember { mutableStateOf(state.settings.sound) }
    var vibrate by remember { mutableStateOf(state.settings.vibrate) }
    var confirmReset by remember { mutableStateOf(false) }

    Scaffold(topBar = {
        TopAppBar(
            title = { Text("设置") },
            navigationIcon = { TextButton(onClick = onDone) { Text("返回") } }
        )
    }) { inner ->
        Column(
            modifier = Modifier
                .padding(inner)
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("每日新词上限", style = MaterialTheme.typography.titleMedium)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(5, 10, 15, 20, 30, 50).forEach { n ->
                            FilterChip(
                                selected = dailyNew == n,
                                onClick = {
                                    dailyNew = n
                                    state.settings.dailyNew = n
                                    state.changed()
                                },
                                label = { Text("$n") }
                            )
                        }
                    }
                    Text("每组单词数", style = MaterialTheme.typography.titleMedium)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(5, 10, 15, 20).forEach { n ->
                            FilterChip(
                                selected = groupSize == n,
                                onClick = {
                                    groupSize = n
                                    state.settings.groupSize = n
                                    state.changed()
                                },
                                label = { Text("$n") }
                            )
                        }
                    }
                    Text("每日复习上限", style = MaterialTheme.typography.titleMedium)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(20, 40, 60, 100, 150, 200).forEach { n ->
                            FilterChip(
                                selected = dailyReview == n,
                                onClick = {
                                    dailyReview = n
                                    state.settings.dailyReview = n
                                    state.changed()
                                },
                                label = { Text("$n") }
                            )
                        }
                    }
                    ToggleRow(
                        label = "自动朗读",
                        checked = autoSpeak,
                        onChange = {
                            autoSpeak = it
                            state.settings.autoSpeak = it
                            state.changed()
                        }
                    )
                    ToggleRow(
                        label = "答题音效",
                        checked = sound,
                        onChange = {
                            sound = it
                            state.settings.sound = it
                            state.changed()
                            if (it) state.sfx.play(Sfx.CORRECT)
                        }
                    )
                    ToggleRow(
                        label = "震动反馈",
                        checked = vibrate,
                        onChange = {
                            vibrate = it
                            state.settings.vibrate = it
                            state.changed()
                        }
                    )
                    Text(
                        when {
                            state.speaker.failed.value ->
                                "离线语音：初始化失败，可改用系统文字转语音。"
                            state.speaker.ready.value ->
                                "离线语音：已内置印尼语语音包，无需联网。"
                            else -> "离线语音：正在初始化语音包…"
                        },
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("关于", style = MaterialTheme.typography.titleMedium)
                    Text(
                        "印尼语背词 0.4.0 · 词库 ${WordDb.all.size} 词",
                        style = MaterialTheme.typography.bodySmall
                    )
                    Text(
                        "每组先选释义，组末统一拼写；答错的词会在本组末尾按熟练度重出。" +
                            "释义参考 CC-CPLUSDICT（CC BY-SA 4.0）与 CC-CEDICT，例句为人工编写，" +
                            "发音使用内置的 Piper 印尼语离线语音模型。全部内容已打包在安装包内，无需联网。",
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }

            OutlinedButton(
                onClick = { confirmReset = true },
                modifier = Modifier.fillMaxWidth()
            ) { Text("清空学习进度") }
        }
    }

    if (confirmReset) {
        AlertDialog(
            onDismissRequest = { confirmReset = false },
            title = { Text("清空学习进度？") },
            text = { Text("所有单词的熟练度和打卡记录都会被删除，且无法恢复。") },
            confirmButton = {
                TextButton(onClick = {
                    state.progress.reset()
                    state.changed()
                    confirmReset = false
                }) { Text("确认清空") }
            },
            dismissButton = {
                TextButton(onClick = { confirmReset = false }) { Text("取消") }
            }
        )
    }
}
