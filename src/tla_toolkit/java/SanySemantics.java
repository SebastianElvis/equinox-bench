// Export the SANY semantic graph of one TLA+ module as JSON.
//
// SANY is the reference TLA+ front end. It resolves EXTENDS, INSTANCE
// substitution, operator arity, and definition scope. A reader that recovers
// those facts with regular expressions gets them wrong on ordinary TLA+: a
// comment between two conjuncts, an INSTANCE that renames a definition, or a
// variable that two modules in one closure declare.
//
// This program runs SANY once and prints what it resolved. It adds no analysis
// of its own, so the Python side reads TLA+ through the same parser that TLC
// and the toolchain use.
//
// Usage: SanySemantics <module-file> [search-directory ...]
// It prints JSON on stdout. It exits non-zero when SANY reports an error.

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.PrintStream;
import java.util.ArrayList;
import java.util.List;

import tla2sany.drivers.SANY;
import tla2sany.modanalyzer.SpecObj;
import tla2sany.semantic.ExternalModuleTable;
import tla2sany.semantic.InstanceNode;
import tla2sany.semantic.ModuleNode;
import tla2sany.semantic.OpDeclNode;
import tla2sany.semantic.OpDefNode;
import tla2sany.semantic.ExprOrOpArgNode;
import tla2sany.semantic.OpApplNode;
import tla2sany.semantic.SemanticNode;
import tla2sany.semantic.StringNode;
import tla2sany.semantic.SymbolNode;
import tla2sany.semantic.ThmOrAssumpDefNode;
import util.SimpleFilenameToStream;

public final class SanySemantics {

    private static String quote(String value) {
        StringBuilder out = new StringBuilder("\"");
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            switch (c) {
                case '"': out.append("\\\""); break;
                case '\\': out.append("\\\\"); break;
                case '\n': out.append("\\n"); break;
                case '\r': out.append("\\r"); break;
                case '\t': out.append("\\t"); break;
                default:
                    if (c < 0x20) {
                        out.append(String.format("\\u%04x", (int) c));
                    } else {
                        out.append(c);
                    }
            }
        }
        return out.append('"').toString();
    }

    private static String list(List<String> items) {
        return "[" + String.join(",", items) + "]";
    }

    private static int beginLine(SemanticNode node) {
        try {
            return node.getLocation().beginLine();
        } catch (RuntimeException error) {
            return -1;
        }
    }

    // TLA+ builds a next-state relation from disjunctions and existential
    // quantifiers over named actions. Recurse through those, and stop at a
    // definition, which is the leaf action that TLC reports coverage for.
    private static final java.util.Set<String> DISJUNCTIVE = java.util.Set.of(
        "$DisjList", "\\lor", "$BoundedExists", "$UnboundedExists"
    );

    private static SemanticNode unwrap(SemanticNode node) {
        while (node instanceof tla2sany.semantic.SubstInNode) {
            node = ((tla2sany.semantic.SubstInNode) node).getBody();
        }
        return node;
    }

    private static boolean isDisjunctive(SemanticNode node) {
        SemanticNode body = unwrap(node);
        if (!(body instanceof OpApplNode)) {
            return false;
        }
        String name = ((OpApplNode) body).getOperator().getName().toString();
        return DISJUNCTIVE.contains(name);
    }

    private static void leafActions(
        SemanticNode node,
        List<String> named,
        boolean[] complete,
        java.util.Set<String> seen
    ) {
        // An INSTANCE wraps the definition it supplies in a substitution node.
        // Step through it, because the actions sit inside.
        if (node instanceof tla2sany.semantic.SubstInNode) {
            leafActions(
                ((tla2sany.semantic.SubstInNode) node).getBody(),
                named, complete, seen
            );
            return;
        }
        if (!(node instanceof OpApplNode)) {
            complete[0] = false;
            return;
        }
        OpApplNode application = (OpApplNode) node;
        SymbolNode operator = application.getOperator();
        String name = operator.getName().toString();
        if (DISJUNCTIVE.contains(name)) {
            for (ExprOrOpArgNode argument : application.getArgs()) {
                if (argument != null) {
                    leafActions(argument, named, complete, seen);
                }
            }
            return;
        }
        if (operator instanceof OpDefNode) {
            // TLC expands a definition whose body is itself a disjunction, and
            // reports coverage for the leaves rather than for the wrapper. So
            // `Philosopher == Loop \/ Think \/ Eat` is not an action, and its
            // three disjuncts are. Follow the same rule, and stop at a name
            // already on the path so a recursive definition terminates.
            OpDefNode definition = (OpDefNode) operator;
            if (!seen.contains(name) && isDisjunctive(definition.getBody())) {
                seen.add(name);
                leafActions(definition.getBody(), named, complete, seen);
                seen.remove(name);
                return;
            }
            if (!named.contains(quote(name))) {
                named.add(quote(name));
            }
            return;
        }
        // An inline action carries no name, so no interface can declare it and
        // no coverage report can count it. Record that the split is partial.
        complete[0] = false;
    }

    // A definition body carries the source text span that SANY resolved. The
    // caller uses it to name the initial and next-state operators without
    // re-parsing the module.
    private static String definition(OpDefNode node) {
        List<String> fields = new ArrayList<>();
        fields.add(quote("name") + ":" + quote(node.getName().toString()));
        fields.add(quote("arity") + ":" + node.getArity());
        // An interface renders a signature with the names the source wrote, so
        // export the formal parameters and not only how many there are.
        List<String> parameters = new ArrayList<>();
        if (node.getParams() != null) {
            for (tla2sany.semantic.FormalParamNode param : node.getParams()) {
                if (param != null) {
                    // An operator parameter keeps its arity, as in `P(_)`.
                    String shape = param.getArity() > 0
                        ? "(" + String.join(", ", java.util.Collections.nCopies(param.getArity(), "_")) + ")"
                        : "";
                    parameters.add(quote(param.getName().toString() + shape));
                }
            }
        }
        fields.add(quote("parameters") + ":[" + String.join(",", parameters) + "]");
        fields.add(quote("local") + ":" + node.isLocal());
        // Level 0 marks a constant definition, which TLC can evaluate once.
        String level = "null";
        try {
            level = Integer.toString(node.getLevel());
        } catch (RuntimeException unchecked) {
            // SANY level-checks only the definitions that a module uses.
        }
        fields.add(quote("level") + ":" + level);
        fields.add(quote("line") + ":" + beginLine(node));
        ModuleNode origin = node.getOriginallyDefinedInModuleNode();
        fields.add(
            quote("module")
                + ":"
                + (origin == null ? "null" : quote(origin.getName().toString()))
        );
        if (node.getBody() != null) {
            SemanticNode body = unwrap(node.getBody());
            if (node.getArity() == 0 && body instanceof StringNode) {
                String literal = ((StringNode) body).getRep().toString();
                fields.add(quote("string_value") + ":" + quote(literal));
            }
            fields.add(
                quote("body") + ":" + quote(node.getBody().toString().trim())
            );
            fields.add(quote("body_line") + ":" + beginLine(node.getBody()));
            List<String> named = new ArrayList<>();
            boolean[] complete = new boolean[] {true};
            leafActions(node.getBody(), named, complete, new java.util.HashSet<>());
            fields.add(quote("leaf_actions") + ":" + list(named));
            fields.add(quote("leaf_actions_complete") + ":" + complete[0]);
        }
        return "{" + String.join(",", fields) + "}";
    }

    private static String module(ModuleNode node) {
        List<String> constants = new ArrayList<>();
        for (OpDeclNode item : node.getConstantDecls()) {
            constants.add(quote(item.getName().toString()));
        }
        List<String> variables = new ArrayList<>();
        for (OpDeclNode item : node.getVariableDecls()) {
            variables.add(quote(item.getName().toString()));
        }
        List<String> definitions = new ArrayList<>();
        for (OpDefNode item : node.getOpDefs()) {
            definitions.add(definition(item));
        }
        List<String> statements = new ArrayList<>();
        for (ThmOrAssumpDefNode item : node.getThmOrAssDefs()) {
            statements.add(quote(item.getName().toString()));
        }
        List<String> instances = new ArrayList<>();
        for (InstanceNode item : node.getInstances()) {
            ModuleNode target = item.getModule();
            List<String> fields = new ArrayList<>();
            fields.add(
                quote("name")
                    + ":"
                    + (item.getName() == null
                        ? "null"
                        : quote(item.getName().toString()))
            );
            fields.add(
                quote("module")
                    + ":"
                    + (target == null ? "null" : quote(target.getName().toString()))
            );
            instances.add("{" + String.join(",", fields) + "}");
        }
        List<String> extended = new ArrayList<>();
        for (ModuleNode item : node.getExtendedModuleSet(false)) {
            extended.add(quote(item.getName().toString()));
        }
        return "{"
            + quote("name") + ":" + quote(node.getName().toString()) + ","
            + quote("constants") + ":" + list(constants) + ","
            + quote("variables") + ":" + list(variables) + ","
            + quote("definitions") + ":" + list(definitions) + ","
            + quote("statements") + ":" + list(statements) + ","
            + quote("instances") + ":" + list(instances) + ","
            + quote("extends") + ":" + list(extended)
            + "}";
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("usage: SanySemantics <module-file> [directory ...]");
            System.exit(2);
        }
        File target = new File(args[0]).getAbsoluteFile();
        List<String> roots = new ArrayList<>();
        roots.add(target.getParent());
        for (int i = 1; i < args.length; i++) {
            roots.add(new File(args[i]).getAbsolutePath());
        }

        // SANY writes progress and diagnostics to this stream. Capture it, so
        // that stdout carries JSON only and a caller can report the diagnostic
        // text when the parse fails.
        ByteArrayOutputStream captured = new ByteArrayOutputStream();
        PrintStream log = new PrintStream(captured, true, "UTF-8");
        // SANY prints its progress through `ToolIO.out`, which starts at the
        // real stdout. Point both at the capture buffer, so that stdout holds
        // JSON and nothing else.
        PrintStream stdout = System.out;
        util.ToolIO.out = log;
        System.setOut(log);
        SpecObj spec = new SpecObj(
            target.getPath(),
            new SimpleFilenameToStream(roots.toArray(new String[0]))
        );
        try {
            SANY.frontEndMain(spec, target.getPath(), log);
        } catch (Exception error) {
            System.err.println(captured.toString("UTF-8"));
            System.err.println("SANY failed: " + error);
            System.exit(1);
        }

        ExternalModuleTable table = spec.getExternalModuleTable();
        ModuleNode root = table.getRootModule();
        if (root == null) {
            System.err.println(captured.toString("UTF-8"));
            System.err.println("SANY resolved no root module");
            System.exit(1);
        }
        List<String> modules = new ArrayList<>();
        for (ModuleNode item : table.getModuleNodes()) {
            if (item != null) {
                modules.add(module(item));
            }
        }
        System.setOut(stdout);
        stdout.println(
            "{"
                + quote("root") + ":" + quote(root.getName().toString()) + ","
                + quote("modules") + ":" + list(modules)
                + "}"
        );
    }
}
