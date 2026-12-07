package com.hepietou.kataid

import android.view.HapticFeedbackConstants
import android.view.View
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.LocalIndication
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

val POS_LABEL = mapOf(
    "n" to "名词", "v" to "动词", "adj" to "形容词", "adv" to "副词",
    "pron" to "代词", "prep" to "介词", "conj" to "连词", "num" to "数词",
    "det" to "限定词", "part" to "语气词", "phr" to "短语"
)

private val COLOR_RIGHT = Color(0xFF2E7D32)
private val COLOR_WRONG = Color(0xFFC62828)

@Composable
fun StatCell(label: String, value: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text(label, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
fun ProficiencyBar(counts: Map<Proficiency, Int>, total: Int) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Proficiency.entries.filter { it != Proficiency.NEW }.forEach { p ->
            val n = counts[p] ?: 0
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(p.label, modifier = Modifier.width(48.dp), style = MaterialTheme.typography.bodySmall)
                Box(
                    modifier = Modifier
                        .weight(1f)
                        .height(10.dp)
                        .clip(RoundedCornerShape(5.dp))
                        .background(MaterialTheme.colorScheme.surfaceVariant)
                ) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(if (total == 0) 0f else n.toFloat() / total)
                            .height(10.dp)
                            .clip(RoundedCornerShape(5.dp))
                            .background(MaterialTheme.colorScheme.primary)
                    )
                }
                Text(
                    "$n",
                    modifier = Modifier.width(56.dp).padding(start = 8.dp),
                    style = MaterialTheme.typography.bodySmall
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(state: AppState, onNavigate: (Screen) -> Unit) {
    val tick = state.tick
    val now = remember(tick) { System.currentTimeMillis() }
    val newCount = remember(tick) { state.progress.newIds(state.settings.dailyNew).size }
    val dueCount = remember(tick) { state.progress.dueIds(now, state.settings.dailyReview).size }
    val learned = remember(tick) { state.progress.learnedCount() }
    val mastered = remember(tick) { state.progress.masteredCount() }
    val streak = remember(tick) { state.progress.streak() }
    val counts = remember(tick) { state.progress.proficiencyCounts() }
    val total = WordDb.all.size

    Scaffold(topBar = { TopAppBar(title = { Text("印尼语背词") }) }) { inner ->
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
                    Text("今日任务", style = MaterialTheme.typography.titleMedium)
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceAround
                    ) {
                        StatCell("连续打卡", "$streak 天")
                        StatCell("待新学", "$newCount")
                        StatCell("待复习", "$dueCount")
                    }
                    LinearProgressIndicator(
                        progress = { if (total == 0) 0f else learned.toFloat() / total },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Text(
                        "词库进度：$learned / $total　已掌握 $mastered",
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("熟练度分布", style = MaterialTheme.typography.titleMedium)
                    ProficiencyBar(counts, total)
                }
            }

            Button(
                onClick = { onNavigate(Screen.Learn) },
                enabled = newCount > 0,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text(if (newCount > 0) "学习新词（$newCount）" else "今日新词已学完")
            }
            Button(
                onClick = { onNavigate(Screen.Review) },
                enabled = dueCount > 0,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text(if (dueCount > 0) "复习（$dueCount）" else "暂无需要复习的词")
            }
            OutlinedButton(
                onClick = { onNavigate(Screen.Wordbook) },
                modifier = Modifier.fillMaxWidth()
            ) { Text("单词本") }
            OutlinedButton(
                onClick = { onNavigate(Screen.Stats) },
                modifier = Modifier.fillMaxWidth()
            ) { Text("学习统计") }
            OutlinedButton(
                onClick = { onNavigate(Screen.Settings) },
                modifier = Modifier.fillMaxWidth()
            ) { Text("设置") }
        }
    }
}

enum class QuizMode { LEARN, REVIEW }

private enum class Stage { CHOICE, SPELL, SUMMARY, DONE }

private fun buildOptions(current: Word): List<Int> {
    val pool = WordDb.all.filter { it.id != current.id && it.z != current.z }
    val samePos = pool.filter { it.p == current.p && it.p.isNotEmpty() }
    val sameUnit = pool.filter { it.unit == current.unit }
    val source = when {
        samePos.size >= 3 -> samePos
        sameUnit.size >= 3 -> sameUnit
        else -> pool
    }
    return (source.shuffled().take(3).map { it.id } + current.id).shuffled()
}

private fun blankWord(sentence: String, word: String): String =
    Regex("\\b" + Regex.escape(word) + "\\b", RegexOption.IGNORE_CASE)
        .replace(sentence, "____")

private fun fireFeedback(state: AppState, view: View, kind: Sfx) {
    if (state.settings.sound) state.sfx.play(kind)
    if (state.settings.vibrate) {
        view.performHapticFeedback(
            when (kind) {
                Sfx.WRONG -> HapticFeedbackConstants.LONG_PRESS
                Sfx.CORRECT -> HapticFeedbackConstants.VIRTUAL_KEY
                else -> HapticFeedbackConstants.KEYBOARD_TAP
            }
        )
    }
}

@Composable
private fun Modifier.pressScale(source: MutableInteractionSource): Modifier {
    val pressed by source.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.96f else 1f, label = "pressScale")
    return this.scale(scale)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun QuizScreen(state: AppState, mode: QuizMode, onDone: () -> Unit) {
    val view = LocalView.current
    val initialIds = remember {
        when (mode) {
            QuizMode.LEARN -> state.progress.newIds(state.settings.dailyNew)
            QuizMode.REVIEW -> state.progress.dueIds(System.currentTimeMillis(), state.settings.dailyReview)
        }
    }
    val groups = remember { initialIds.chunked(state.settings.groupSize.coerceAtLeast(1)) }
    val freshSet = remember { if (mode == QuizMode.LEARN) initialIds.toSet() else emptySet() }

    var groupIndex by remember { mutableStateOf(0) }
    var stage by remember { mutableStateOf(Stage.CHOICE) }
    val queue = remember { mutableStateListOf<Int>().also { it.addAll(groups.firstOrNull() ?: emptyList()) } }
    var pos by remember { mutableStateOf(0) }
    var answered by remember { mutableStateOf(false) }
    var correct by remember { mutableStateOf(false) }
    var selected by remember { mutableStateOf(-1) }
    var input by remember { mutableStateOf("") }
    var rightCount by remember { mutableStateOf(0) }
    var totalCount by remember { mutableStateOf(0) }
    var groupRight by remember { mutableStateOf(0) }
    var groupTotal by remember { mutableStateOf(0) }
    val requeued = remember { HashMap<Int, Int>() }
    val groupStats = remember { mutableStateMapOf<Int, Pair<Int, Int>>() }

    val title = if (mode == QuizMode.LEARN) "学习新词" else "复习"
    val stageLabel = if (stage == Stage.SPELL) "拼写" else "选择释义"

    fun startPhase(next: Stage) {
        stage = next
        queue.clear()
        queue.addAll(groups[groupIndex])
        pos = 0
        requeued.clear()
        answered = false
        correct = false
        selected = -1
        input = ""
    }

    fun record(word: Word, ok: Boolean) {
        val now = System.currentTimeMillis()
        val wasNew = word.id in freshSet
        val st = state.progress.stateOf(word.id)
        Srs.apply(st, ok, now)
        val day = state.progress.todayStat()
        day.total++
        if (ok) day.correct++
        if (wasNew) day.newCount++ else day.reviewCount++
        totalCount++
        if (ok) rightCount++
        groupTotal++
        if (ok) groupRight++
        val prev = groupStats[word.id] ?: (0 to 0)
        groupStats[word.id] = (prev.first + if (ok) 1 else 0) to (prev.second + 1)
        if (!ok) {
            val want = Srs.repeatCount(st)
            val add = want - (requeued[word.id] ?: 0)
            if (add > 0) {
                repeat(add) { queue.add(word.id) }
                requeued[word.id] = want
            }
        }
        state.changed()
    }

    fun advance() {
        answered = false
        correct = false
        selected = -1
        input = ""
        if (pos + 1 < queue.size) {
            pos++
        } else if (stage == Stage.CHOICE) {
            startPhase(Stage.SPELL)
        } else {
            stage = Stage.SUMMARY
            if (state.settings.sound) state.sfx.play(Sfx.DONE)
        }
    }

    fun nextGroup() {
        if (groupIndex + 1 < groups.size) {
            groupIndex++
            groupStats.clear()
            groupRight = 0
            groupTotal = 0
            startPhase(Stage.CHOICE)
        } else {
            stage = Stage.DONE
        }
    }

    Scaffold(topBar = {
        TopAppBar(
            title = { Text(title) },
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
            when {
                groups.isEmpty() -> {
                    Text("没有需要${title}的单词", style = MaterialTheme.typography.titleMedium)
                    Button(onClick = onDone) { Text("返回首页") }
                }

                stage == Stage.DONE -> {
                    Text("本轮完成", style = MaterialTheme.typography.titleLarge)
                    Text("共答对 $rightCount / $totalCount")
                    Button(onClick = onDone, modifier = Modifier.fillMaxWidth()) { Text("返回首页") }
                }

                stage == Stage.SUMMARY -> {
                    Text(
                        "第 ${groupIndex + 1} 组完成",
                        style = MaterialTheme.typography.titleLarge
                    )
                    Text("本组答对 $groupRight / $groupTotal", style = MaterialTheme.typography.bodyMedium)
                    groups[groupIndex].forEach { id ->
                        val w = WordDb.byId(id) ?: return@forEach
                        val stat = groupStats[id] ?: (0 to 0)
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Row(
                                modifier = Modifier.fillMaxWidth().padding(12.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(w.w, fontSize = 18.sp, fontWeight = FontWeight.Medium)
                                    Text(w.z, style = MaterialTheme.typography.bodySmall)
                                }
                                Column(horizontalAlignment = Alignment.End) {
                                    Text(
                                        state.progress.proficiencyOf(id).label,
                                        style = MaterialTheme.typography.bodySmall
                                    )
                                    Text(
                                        "${stat.first}/${stat.second}",
                                        style = MaterialTheme.typography.bodySmall
                                    )
                                }
                                TextButton(onClick = { state.speaker.speak(w.w) }) { Text("🔊") }
                            }
                        }
                    }
                    Button(
                        onClick = {
                            fireFeedback(state, view, Sfx.CLICK)
                            nextGroup()
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(if (groupIndex + 1 < groups.size) "下一组" else "完成本轮")
                    }
                }

                else -> {
                    val word = WordDb.byId(queue[pos])
                    if (word == null) {
                        LaunchedEffect(pos, stage) { advance() }
                    } else {
                        LaunchedEffect(word.id, pos, stage) {
                            if (stage == Stage.CHOICE && state.settings.autoSpeak) {
                                state.speaker.speak(word.w)
                            }
                        }

                        Text(
                            "第 ${groupIndex + 1} / ${groups.size} 组 · $stageLabel ${pos + 1}/${queue.size}",
                            style = MaterialTheme.typography.bodySmall
                        )
                        LinearProgressIndicator(
                            progress = { (pos + 1f) / queue.size },
                            modifier = Modifier.fillMaxWidth()
                        )

                        if (stage == Stage.CHOICE) {
                            val options = remember(word.id, pos) { buildOptions(word) }

                            Card(modifier = Modifier.fillMaxWidth()) {
                                Column(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .padding(20.dp),
                                    horizontalAlignment = Alignment.CenterHorizontally,
                                    verticalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Text(word.w, fontSize = 34.sp, fontWeight = FontWeight.Bold)
                                    if (word.p.isNotEmpty()) {
                                        Text(
                                            POS_LABEL[word.p] ?: word.p,
                                            style = MaterialTheme.typography.bodySmall
                                        )
                                    }
                                    TextButton(onClick = { state.speaker.speak(word.w) }) {
                                        Text("🔊 朗读")
                                    }
                                }
                            }

                            options.forEach { id ->
                                val option = WordDb.byId(id) ?: return@forEach
                                val source = remember(id, pos) { MutableInteractionSource() }
                                val target = when {
                                    !answered -> MaterialTheme.colorScheme.surfaceVariant
                                    id == word.id -> COLOR_RIGHT
                                    id == selected -> COLOR_WRONG
                                    else -> MaterialTheme.colorScheme.surfaceVariant
                                }
                                val container by animateColorAsState(target, label = "optionColor")
                                Card(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .pressScale(source)
                                        .clickable(
                                            interactionSource = source,
                                            indication = LocalIndication.current
                                        ) {
                                            if (answered) return@clickable
                                            val ok = id == word.id
                                            record(word, ok)
                                            answered = true
                                            correct = ok
                                            selected = id
                                            fireFeedback(
                                                state, view,
                                                if (ok) Sfx.CORRECT else Sfx.WRONG
                                            )
                                        },
                                    colors = CardDefaults.cardColors(containerColor = container)
                                ) {
                                    Text(
                                        option.z,
                                        modifier = Modifier.padding(16.dp),
                                        color = if (answered && (id == word.id || id == selected))
                                            Color.White else MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                            }
                        } else {
                            Card(modifier = Modifier.fillMaxWidth()) {
                                Column(
                                    modifier = Modifier.padding(20.dp),
                                    verticalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    Text(word.z, fontSize = 26.sp, fontWeight = FontWeight.Bold)
                                    if (word.p.isNotEmpty()) {
                                        Text(
                                            POS_LABEL[word.p] ?: word.p,
                                            style = MaterialTheme.typography.bodySmall
                                        )
                                    }
                                    Text(blankWord(word.e, word.w))
                                    Text(word.ez, style = MaterialTheme.typography.bodySmall)
                                    TextButton(onClick = { state.speaker.speak(word.w) }) {
                                        Text("🔊 听发音")
                                    }
                                }
                            }

                            OutlinedTextField(
                                value = input,
                                onValueChange = { if (!answered) input = it },
                                label = { Text("输入印尼语单词") },
                                singleLine = true,
                                enabled = !answered,
                                modifier = Modifier.fillMaxWidth()
                            )

                            if (!answered) {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Button(
                                        onClick = {
                                            if (input.isBlank()) return@Button
                                            val ok = input.trim().equals(word.w, ignoreCase = true)
                                            record(word, ok)
                                            answered = true
                                            correct = ok
                                            fireFeedback(
                                                state, view,
                                                if (ok) Sfx.CORRECT else Sfx.WRONG
                                            )
                                        },
                                        modifier = Modifier.weight(1f)
                                    ) { Text("提交") }
                                    OutlinedButton(
                                        onClick = {
                                            record(word, false)
                                            answered = true
                                            correct = false
                                            fireFeedback(state, view, Sfx.WRONG)
                                        },
                                        modifier = Modifier.weight(1f)
                                    ) { Text("不会") }
                                }
                            }
                        }

                        if (answered) {
                            Card(modifier = Modifier.fillMaxWidth()) {
                                Column(
                                    modifier = Modifier.padding(16.dp),
                                    verticalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Text(
                                        when {
                                            correct -> "✅ 正确"
                                            stage == Stage.SPELL -> "❌ 正确拼写：${word.w}"
                                            else -> "❌ 正确释义：${word.z}"
                                        },
                                        style = MaterialTheme.typography.titleMedium
                                    )
                                    Text(word.e)
                                    Text(word.ez, style = MaterialTheme.typography.bodySmall)
                                    if (word.note.isNotEmpty()) {
                                        Text("提示：${word.note}", style = MaterialTheme.typography.bodySmall)
                                    }
                                    TextButton(onClick = { state.speaker.speak(word.e) }) {
                                        Text("🔊 例句发音")
                                    }
                                    Button(
                                        onClick = {
                                            fireFeedback(state, view, Sfx.CLICK)
                                            advance()
                                        },
                                        modifier = Modifier.fillMaxWidth()
                                    ) { Text("下一个") }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
