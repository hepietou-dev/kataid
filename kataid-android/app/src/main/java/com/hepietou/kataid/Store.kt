package com.hepietou.kataid

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

data class WordState(
    var level: Int = 0,
    var due: Long = 0L,
    var correct: Int = 0,
    var wrong: Int = 0
)

data class DayStat(
    var newCount: Int = 0,
    var reviewCount: Int = 0,
    var total: Int = 0,
    var correct: Int = 0
)

enum class Proficiency(val label: String, val stars: Int) {
    NEW("未学", 0),
    WEAK("陌生", 1),
    SHAKY("模糊", 2),
    KNOWN("认识", 3),
    FAMILIAR("熟悉", 4),
    MASTERED("掌握", 5)
}

object Srs {
    val INTERVALS = intArrayOf(1, 2, 4, 7, 15, 30)
    const val MAX_LEVEL = 6
    private const val DAY = 86_400_000L

    fun apply(state: WordState, correct: Boolean, now: Long) {
        if (correct) {
            state.level = (state.level + 1).coerceAtMost(MAX_LEVEL)
            state.correct++
            val days = INTERVALS[(state.level - 1).coerceIn(0, INTERVALS.size - 1)]
            state.due = now + days * DAY
        } else {
            state.level = 0
            state.wrong++
            state.due = now + DAY
        }
    }

    fun accuracy(state: WordState): Double {
        val total = state.correct + state.wrong
        return if (total == 0) 0.0 else state.correct.toDouble() / total
    }

    fun proficiency(state: WordState?): Proficiency {
        if (state == null || state.correct + state.wrong == 0) return Proficiency.NEW
        val acc = accuracy(state)
        return when {
            acc >= 0.95 && state.level >= 4 -> Proficiency.MASTERED
            acc >= 0.85 -> Proficiency.FAMILIAR
            acc >= 0.70 -> Proficiency.KNOWN
            acc >= 0.50 -> Proficiency.SHAKY
            else -> Proficiency.WEAK
        }
    }

    /** 正确率不足的词始终进入复习；正确率高的词只在遗忘曲线到期时出现。 */
    fun inReviewPool(state: WordState, now: Long): Boolean {
        if (state.correct + state.wrong == 0) return false
        if (accuracy(state) < 0.8) return true
        return state.due <= now
    }

    /** 答错后在本轮末尾重复出现的次数，越不熟练重复越多；答错至少重出一次。 */
    fun repeatCount(state: WordState): Int {
        if (state.correct + state.wrong == 0) return 3
        val acc = accuracy(state)
        return when {
            acc < 0.5 -> 3
            acc < 0.75 -> 2
            else -> 1
        }
    }
}

class ProgressStore(context: Context) {
    private val file = File(context.filesDir, "progress.json")
    private val fmt = SimpleDateFormat("yyyy-MM-dd", Locale.US)
    val states = HashMap<Int, WordState>()
    val days = HashMap<String, DayStat>()

    init {
        load()
    }

    private fun load() {
        if (!file.exists()) return
        try {
            val root = JSONObject(file.readText())
            val s = root.optJSONObject("states")
            if (s != null) {
                for (k in s.keys()) {
                    val o = s.getJSONObject(k)
                    states[k.toInt()] = WordState(
                        level = o.optInt("l", 0),
                        due = o.optLong("d", 0L),
                        correct = o.optInt("c", 0),
                        wrong = o.optInt("w", 0)
                    )
                }
            }
            val d = root.optJSONObject("days")
            if (d != null) {
                for (k in d.keys()) {
                    val o = d.getJSONObject(k)
                    days[k] = DayStat(
                        newCount = o.optInt("n", 0),
                        reviewCount = o.optInt("r", 0),
                        total = o.optInt("t", 0),
                        correct = o.optInt("c", 0)
                    )
                }
            }
        } catch (_: Exception) {
            // 进度文件损坏时从空进度开始，避免启动崩溃
        }
    }

    fun save() {
        val statesJson = JSONObject()
        for ((id, st) in states) {
            statesJson.put(
                id.toString(),
                JSONObject()
                    .put("l", st.level)
                    .put("d", st.due)
                    .put("c", st.correct)
                    .put("w", st.wrong)
            )
        }
        val daysJson = JSONObject()
        for ((k, v) in days) {
            daysJson.put(
                k,
                JSONObject()
                    .put("n", v.newCount)
                    .put("r", v.reviewCount)
                    .put("t", v.total)
                    .put("c", v.correct)
            )
        }
        val root = JSONObject().put("states", statesJson).put("days", daysJson)
        val tmp = File(file.parentFile, "progress.json.tmp")
        tmp.writeText(root.toString())
        if (file.exists()) file.delete()
        tmp.renameTo(file)
    }

    fun stateOf(id: Int): WordState = states.getOrPut(id) { WordState() }

    fun proficiencyOf(id: Int): Proficiency = Srs.proficiency(states[id])

    fun dayKey(t: Long): String = fmt.format(Date(t))

    fun today(): String = dayKey(System.currentTimeMillis())

    fun todayStat(): DayStat = days.getOrPut(today()) { DayStat() }

    fun isNew(id: Int): Boolean =
        states[id]?.let { it.level == 0 && it.correct == 0 && it.wrong == 0 } ?: true

    fun dueIds(now: Long, limit: Int): List<Int> =
        states.filter { Srs.inReviewPool(it.value, now) }
            .entries
            .sortedWith(
                compareBy({ Srs.accuracy(it.value) }, { it.value.due })
            )
            .take(limit)
            .map { it.key }

    fun newIds(limit: Int): List<Int> {
        val out = ArrayList<Int>(limit)
        for (w in WordDb.all) {
            if (out.size >= limit) break
            if (isNew(w.id)) out.add(w.id)
        }
        return out
    }

    fun learnedCount(): Int = states.count { it.value.correct + it.value.wrong > 0 }

    fun masteredCount(): Int = states.count { Srs.proficiency(it.value) == Proficiency.MASTERED }

    fun wrongIds(): List<Int> = states.filter { it.value.wrong > 0 }.keys.sorted()

    fun proficiencyCounts(): Map<Proficiency, Int> {
        val counts = Proficiency.entries.associateWith { 0 }.toMutableMap()
        for (st in states.values) {
            val p = Srs.proficiency(st)
            counts[p] = (counts[p] ?: 0) + 1
        }
        counts[Proficiency.NEW] = WordDb.all.size - states.size
        return counts
    }

    fun streak(): Int {
        var n = 0
        var t = System.currentTimeMillis()
        if ((days[today()]?.total ?: 0) == 0) t -= 86_400_000L
        while ((days[dayKey(t)]?.total ?: 0) > 0) {
            n++
            t -= 86_400_000L
        }
        return n
    }

    fun reset() {
        states.clear()
        days.clear()
        save()
    }
}

class Settings(context: Context) {
    private val sp = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    var dailyNew: Int
        get() = sp.getInt("daily_new", 15)
        set(v) = sp.edit().putInt("daily_new", v).apply()

    var dailyReview: Int
        get() = sp.getInt("daily_review", 60)
        set(v) = sp.edit().putInt("daily_review", v).apply()

    var groupSize: Int
        get() = sp.getInt("group_size", 10)
        set(v) = sp.edit().putInt("group_size", v).apply()

    var autoSpeak: Boolean
        get() = sp.getBoolean("auto_speak", true)
        set(v) = sp.edit().putBoolean("auto_speak", v).apply()

    var sound: Boolean
        get() = sp.getBoolean("sound", true)
        set(v) = sp.edit().putBoolean("sound", v).apply()

    var vibrate: Boolean
        get() = sp.getBoolean("vibrate", true)
        set(v) = sp.edit().putBoolean("vibrate", v).apply()
}
