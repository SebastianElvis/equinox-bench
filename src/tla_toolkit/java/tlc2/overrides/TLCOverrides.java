// Keep the model checker out of the values that a specification computes.
//
// A TLA+ operator depends on its arguments only. TLC replaces some standard
// operators with Java code that also reads the random seed, the clock, or the
// progress of the search, or that stops the search. This class replaces that
// code. TLC loads it through its documented extension point, so the pinned JAR
// stays unchanged.
//
// TLC calls these methods at the moment of use. A new name, a helper module,
// or a configuration override therefore cannot avoid them, and an operator
// that TLC never evaluates causes no error.

package tlc2.overrides;

import java.util.TreeSet;

import tlc2.output.EC;
import tlc2.tool.EvalException;
import tlc2.value.impl.BoolValue;
import tlc2.value.impl.FcnRcdValue;
import tlc2.value.impl.IntValue;
import tlc2.value.impl.SetEnumValue;
import tlc2.value.impl.StringValue;
import tlc2.value.impl.Value;

public final class TLCOverrides implements ITLCOverrides {

    // `toolchain.py` sets this property.
    private static final boolean LEVEL_ALLOWED =
        Boolean.getBoolean("tla.toolkit.level");
    private static final String REFUSED = "Refused checker-dependent operator ";

    @Override
    public Class[] get() {
        return new Class[] {TLCOverrides.class};
    }

    private static EvalException refuse(String operator) {
        return new EvalException(EC.GENERAL, REFUSED + operator);
    }

    @TLAPlusOperator(identifier = "RandomElement", module = "TLC", warn = false)
    public static Value randomElement(Value set) {
        throw refuse("RandomElement");
    }

    @TLAPlusOperator(identifier = "RandomSubset", module = "Randomization", warn = false)
    public static Value randomSubset(Value size, Value set) {
        throw refuse("RandomSubset");
    }

    @TLAPlusOperator(identifier = "RandomSetOfSubsets", module = "Randomization", warn = false)
    public static Value randomSetOfSubsets(Value count, Value size, Value set) {
        throw refuse("RandomSetOfSubsets");
    }

    @TLAPlusOperator(identifier = "JavaTime", module = "TLC", warn = false)
    public static Value javaTime() {
        throw refuse("JavaTime");
    }

    // A numbered register has the value TRUE, as the TLA+ definition states.
    // Nothing can read the register. A string such as "exit" controls TLC.
    @TLAPlusOperator(identifier = "TLCSet", module = "TLC", warn = false)
    public static Value tlcSet(Value key, Value value) {
        if (key instanceof IntValue) {
            return BoolValue.ValTrue;
        }
        throw refuse("TLCSet");
    }

    @TLAPlusOperator(identifier = "TLCGet", module = "TLC", warn = false)
    public static Value tlcGet(Value key) {
        if (LEVEL_ALLOWED
            && key instanceof StringValue
            && ((StringValue) key).val.equals("level")) {
            return tlc2.module.TLC.TLCGet(key);
        }
        throw refuse("TLCGet");
    }

    // TLC prints a value in the form that it stores. Two equal values can have
    // two forms, so the original operator can tell them apart.
    @TLAPlusOperator(identifier = "ToString", module = "TLC", warn = false)
    public static Value string(Value value) {
        return new StringValue(canonical(value));
    }

    // A sequence and a record are functions, so one form covers all three. The
    // sorted set drops a repeated element and fixes one order for every run.
    private static String canonical(Value value) {
        TreeSet<String> parts = new TreeSet<>();
        FcnRcdValue function = (FcnRcdValue) value.toFcnRcd();
        if (function != null) {
            Value[] domain = function.getDomainAsValues();
            for (int i = 0; i < domain.length; i++) {
                parts.add(canonical(domain[i]) + " :> " + canonical(function.values[i]));
            }
            return "(" + String.join(" @@ ", parts) + ")";
        }
        SetEnumValue set = (SetEnumValue) value.toSetEnum();
        if (set != null) {
            for (Value element : set.elems.toArray()) {
                parts.add(canonical(element));
            }
            return "{" + String.join(", ", parts) + "}";
        }
        return value.toString();
    }
}
