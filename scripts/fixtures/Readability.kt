// Two alternatives for each decision. Each class shares the same observable contract.
class Trace {
    val calls = mutableListOf<String>()
    fun load(n: Int): Int { calls.add("load:$n"); return n }
    fun record(n: Int): Int { calls.add("record:$n"); return n }
}

// KTD-1
class Inline(val t: Trace) {
    fun run(n: Int): Int {
        val units = t.load(n)
        return t.record(maxOf(0, units - 2))
    }
}
class Named(val t: Trace) {
    fun run(n: Int): Int {
        val units = t.load(n)
        val billableUnits = maxOf(0, units - 2)
        return t.record(billableUnits)
    }
}

// KTD-4
class Flat(val t: Trace) {
    fun run(n: Int): Int {
        val units = t.load(n)
        return if (units > 0) charge(units) else 0
    }
    private fun charge(n: Int) = t.record(price(n))
    private fun price(n: Int) = n * 2
}
class Deep(val t: Trace) {
    fun run(n: Int) = settle(t.load(n))
    private fun settle(n: Int) = if (n > 0) charge(n) else 0
    private fun charge(n: Int) = t.record(price(n))
    private fun price(n: Int) = n * 2
}

// KTD-5
class Guard(val t: Trace) {
    fun run(n: Int): Int {
        val units = t.load(n)
        if (units <= 0) return 0
        for (i in 1..units) {
            if (i % 2 == 0) {
                if (i > 3) return t.record(i)
            }
        }
        return 0
    }
}
class Nested(val t: Trace) {
    fun run(n: Int): Int {
        val units = t.load(n)
        if (units > 0) {
            for (i in 1..units) {
                if (i % 2 == 0) {
                    if (i > 3) return t.record(i)
                }
            }
        }
        return 0
    }
}

// KTD-6
class Short(val t: Trace) {
    fun run(n: Int) = t.record(remainingUnits(t.load(n)))
    private fun remainingUnits(n: Int) = maxOf(0, 10 - n)
}
class LongName(val t: Trace) {
    fun run(n: Int) = t.record(remainingUnitsBeforeMonthlyRenewal(t.load(n)))
    private fun remainingUnitsBeforeMonthlyRenewal(n: Int) = maxOf(0, 10 - n)
}

// KTD-9
class Concrete(val t: Trace) {
    private class Fee { fun amount(n: Int) = maxOf(0, n - 2) }
    private val fee = Fee()
    fun run(n: Int) = t.record(fee.amount(t.load(n)))
}
class Strategy(val t: Trace) {
    private interface Pricing { fun amount(n: Int): Int }
    private class Fee : Pricing { override fun amount(n: Int) = maxOf(0, n - 2) }
    private val fee: Pricing = Fee()
    fun run(n: Int) = t.record(fee.amount(t.load(n)))
}

// Checks
fun main() {
    for (n in -2..12) {
        fun verify(expected: Int, writes: Boolean, run: (Trace) -> Int) {
            val trace = Trace()
            check(run(trace) == expected)
            val calls = mutableListOf("load:$n")
            if (writes) calls.add("record:$expected")
            check(trace.calls == calls)
        }
        val fee = if (n > 2) n - 2 else 0
        verify(fee, true) { Inline(it).run(n) }
        verify(fee, true) { Named(it).run(n) }
        verify(maxOf(0, n * 2), n > 0) { Flat(it).run(n) }
        verify(maxOf(0, n * 2), n > 0) { Deep(it).run(n) }
        verify(if (n >= 4) 4 else 0, n >= 4) { Guard(it).run(n) }
        verify(if (n >= 4) 4 else 0, n >= 4) { Nested(it).run(n) }
        verify(maxOf(0, 10 - n), true) { Short(it).run(n) }
        verify(maxOf(0, 10 - n), true) { LongName(it).run(n) }
        verify(fee, true) { Concrete(it).run(n) }
        verify(fee, true) { Strategy(it).run(n) }
    }
    println("PASS  5 pairs, 15 inputs each, results and exact call traces")
}
