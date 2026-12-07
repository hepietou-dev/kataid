package com.hepietou.kataid

import android.content.Context
import org.json.JSONObject

data class Word(
    val id: Int,
    val w: String,
    val z: String,
    val p: String,
    val e: String,
    val ez: String,
    val note: String,
    val unit: Int,
    val unitName: String
)

object WordDb {
    private var words: List<Word> = emptyList()
    private var index: Map<Int, Word> = emptyMap()

    val all: List<Word> get() = words

    fun load(context: Context) {
        if (words.isNotEmpty()) return
        val text = context.assets.open("words.json").bufferedReader().use { it.readText() }
        val units = JSONObject(text).getJSONArray("units")
        val list = ArrayList<Word>(5200)
        for (u in 0 until units.length()) {
            val unit = units.getJSONObject(u)
            val uid = unit.getInt("id")
            val uname = unit.getString("name")
            val arr = unit.getJSONArray("words")
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                list.add(
                    Word(
                        id = o.getInt("id"),
                        w = o.getString("w"),
                        z = o.getString("z"),
                        p = o.optString("p", ""),
                        e = o.getString("e"),
                        ez = o.getString("ez"),
                        note = o.optString("n", ""),
                        unit = uid,
                        unitName = uname
                    )
                )
            }
        }
        words = list
        index = list.associateBy { it.id }
    }

    fun byId(id: Int): Word? = index[id]

    fun units(): List<Pair<Int, String>> = words.map { it.unit to it.unitName }.distinct()
}
