// Export the source position of every name that a rename must edit.
//
// SANY resolves each name to one declaration node. This program compares the
// nodes, not the spelling, so a record field or a bound name with the same
// spelling as a state variable does not count. It reads the root module and
// the modules that the root extends. An instantiated module keeps its own
// declarations, so a rename of the root must not edit it.
//
// Usage: SanyPositions <module-file> [search-directory ...]
// It prints JSON on stdout. It exits non-zero when SANY reports an error.

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.PrintStream;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.Hashtable;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import tla2sany.drivers.SANY;
import tla2sany.explorer.ExploreNode;
import tla2sany.explorer.ExplorerVisitor;
import tla2sany.modanalyzer.SpecObj;
import tla2sany.semantic.InstanceNode;
import tla2sany.semantic.LetInNode;
import tla2sany.semantic.ModuleNode;
import tla2sany.semantic.OpApplNode;
import tla2sany.semantic.OpArgNode;
import tla2sany.semantic.OpDeclNode;
import tla2sany.semantic.OpDefNode;
import tla2sany.semantic.SemanticNode;
import tla2sany.semantic.Subst;
import tla2sany.semantic.SubstInNode;
import tla2sany.semantic.SymbolNode;
import tla2sany.st.Location;
import tla2sany.st.SyntaxTreeConstants;
import tla2sany.st.TreeNode;
import util.SimpleFilenameToStream;

public final class SanyPositions {

    private static final Pattern REPEATED = Pattern.compile(
        "Multiple declarations or definitions for symbol (\\S+?)\\.\\s");

    private static String quote(String value) {
        StringBuilder out = new StringBuilder("\"");
        for (char c : value.toCharArray()) {
            if (c == '"' || c == '\\') {
                out.append('\\').append(c);
            } else if (c < 0x20) {
                out.append(String.format("\\u%04x", (int) c));
            } else {
                out.append(c);
            }
        }
        return out.append('"').toString();
    }

    private static String site(String name, String module, Location at) {
        return "{\"name\":" + quote(name) + ",\"module\":" + quote(module)
            + ",\"line\":" + at.beginLine() + ",\"column\":" + at.beginColumn() + "}";
    }

    private static List<TreeNode> leaves(TreeNode node) {
        List<TreeNode> found = new ArrayList<>();
        TreeNode[] heirs = node.heirs();
        if (heirs == null || heirs.length == 0) {
            found.add(node);
            return found;
        }
        for (TreeNode heir : heirs) {
            found.addAll(leaves(heir));
        }
        return found;
    }

    // SANY 1.7.4 keeps these two arrays private and gives no accessor.
    private static Object privateArray(Object owner, Class<?> type)
        throws IllegalAccessException {
        for (Field field : owner.getClass().getDeclaredFields()) {
            if (field.getType() == type) {
                field.setAccessible(true);
                return field.get(owner);
            }
        }
        throw new IllegalStateException(
            owner.getClass().getSimpleName() + " has no " + type.getSimpleName());
    }

    private static void declarations(TreeNode node, List<String> ranges) {
        int kind = node.getKind();
        if (kind == SyntaxTreeConstants.N_VariableDeclaration
            || kind == SyntaxTreeConstants.N_ParamDeclaration) {
            Location at = node.getLocation();
            ranges.add("[" + at.beginLine() + "," + at.beginColumn() + ","
                + at.endLine() + "," + at.endColumn() + "]");
        } else if (node.heirs() != null) {
            for (TreeNode heir : node.heirs()) {
                declarations(heir, ranges);
            }
        }
    }

    // Give each operator definition of the module body with its tokens. Equal
    // tokens mean equal definitions, whatever the layout and the comments are.
    private static void operators(TreeNode node, List<String> found) {
        if (node.getKind() == SyntaxTreeConstants.N_OperatorDefinition) {
            Location at = node.getLocation();
            List<String> tokens = new ArrayList<>();
            for (TreeNode leaf : leaves(node)) {
                tokens.add(quote(leaf.getImage()));
            }
            found.add("{\"range\":[" + at.beginLine() + "," + at.beginColumn() + ","
                + at.endLine() + "," + at.endColumn() + "],\"tokens\":["
                + String.join(",", tokens) + "]}");
        } else if (node.getKind() != SyntaxTreeConstants.N_Module || found.isEmpty()) {
            if (node.heirs() != null) {
                for (TreeNode heir : node.heirs()) {
                    operators(heir, found);
                }
            }
        }
    }

    // An unnamed INSTANCE can map each declaration to the same name. The body
    // of that module, without its declarations, then has the same meaning.
    private static boolean isIdentity(InstanceNode node) throws IllegalAccessException {
        if (node.getName() != null || node.getLocal()) {
            return false;
        }
        for (Subst item : (Subst[]) privateArray(node, Subst[].class)) {
            SymbolNode value = null;
            if (item.getExpr() instanceof OpApplNode
                && ((OpApplNode) item.getExpr()).getArgs().length == 0) {
                value = ((OpApplNode) item.getExpr()).getOperator();
            } else if (item.getExpr() instanceof OpArgNode) {
                value = ((OpArgNode) item.getExpr()).getOp();
            }
            if (value == null || value.getName() != item.getOp().getName()) {
                return false;
            }
        }
        return true;
    }

    // SANY keeps one node for a repeated VARIABLE declaration, and it does not
    // visit a DEF clause of a proof. The syntax tree holds both.
    private static void syntaxSites(
        TreeNode node, String module, Set<String> variables,
        Set<String> definitions, List<String> sites
    ) {
        int kind = node.getKind();
        if (kind == SyntaxTreeConstants.N_VariableDeclaration) {
            for (TreeNode leaf : leaves(node)) {
                if (variables.contains(leaf.getImage())) {
                    sites.add(site(leaf.getImage(), module, leaf.getLocation()));
                }
            }
            return;
        }
        if (kind == SyntaxTreeConstants.N_TerminalProof
            || kind == SyntaxTreeConstants.N_UseOrHide) {
            boolean inside = false;
            String previous = "";
            for (TreeNode leaf : leaves(node)) {
                String image = leaf.getImage();
                if (image.equals("DEF") || image.equals("DEFS")) {
                    inside = true;
                } else if (inside && definitions.contains(image)
                    && !previous.equals("!")) {
                    sites.add(site(image, module, leaf.getLocation()));
                }
                previous = image;
            }
            return;
        }
        if (node.heirs() != null) {
            for (TreeNode heir : node.heirs()) {
                syntaxSites(heir, module, variables, definitions, sites);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("usage: SanyPositions <module-file>");
            System.exit(2);
        }
        File target = new File(args[0]).getAbsoluteFile();
        ByteArrayOutputStream captured = new ByteArrayOutputStream();
        PrintStream log = new PrintStream(captured, true, "UTF-8");
        PrintStream stdout = System.out;
        util.ToolIO.out = log;
        System.setOut(log);
        SpecObj spec = new SpecObj(target.getPath(),
            new SimpleFilenameToStream(target.getParent()));
        SANY.frontEndMain(spec, target.getPath(), log);
        ModuleNode root = spec.getExternalModuleTable() == null
            ? null : spec.getExternalModuleTable().getRootModule();
        if (root == null || spec.getSemanticErrors().isFailure()) {
            System.err.println(captured.toString("UTF-8"));
            System.exit(1);
        }
        // Two extended modules define one name in different ways. Each of them
        // reads its own definition, but the copy is one module. SANY writes
        // this warning to its log only.
        if (captured.toString("UTF-8").contains("' conflicts with ")) {
            System.err.println(captured.toString("UTF-8"));
            System.exit(1);
        }

        // One node can stand for a variable or for a definition of the root.
        Set<SymbolNode> symbols = Collections.newSetFromMap(new IdentityHashMap<>());
        Map<String, OpDeclNode> variables = new HashMap<>();
        for (OpDeclNode item : root.getVariableDecls()) {
            symbols.add(item);
            variables.put(item.getName().toString(), item);
        }
        List<String> sites = new ArrayList<>();
        Map<String, OpDefNode> definitions = new HashMap<>();
        for (OpDefNode item : root.getOpDefs()) {
            String name = item.getName().toString();
            symbols.add(item);
            definitions.put(name, item);
        }

        List<ModuleNode> chain = new ArrayList<>();
        chain.add(root);
        chain.addAll(root.getExtendedModuleSet(true));
        Set<SemanticNode> implicit = Collections.newSetFromMap(new IdentityHashMap<>());
        Set<OpApplNode> references = Collections.newSetFromMap(new IdentityHashMap<>());
        Set<InstanceNode> instances = Collections.newSetFromMap(new IdentityHashMap<>());
        List<LetInNode> lets = new ArrayList<>();
        ExplorerVisitor visitor = new ExplorerVisitor() {
            @Override
            public void preVisit(ExploreNode node) {
                if (node instanceof LetInNode) {
                    lets.add((LetInNode) node);
                } else if (node instanceof InstanceNode) {
                    instances.add((InstanceNode) node);
                } else if (node instanceof SubstInNode) {
                    for (Subst item : ((SubstInNode) node).getSubsts()) {
                        if (item.getExprSTN() == null) {
                            implicit.add(item.getExpr());
                        }
                    }
                } else if (node instanceof OpApplNode
                    && symbols.contains(((OpApplNode) node).getOperator())) {
                    references.add((OpApplNode) node);
                }
            }

            @Override
            public void postVisit(ExploreNode node) {
            }
        };
        Hashtable<Integer, ExploreNode> visited = new Hashtable<>();
        List<String> modules = new ArrayList<>();
        List<String> identities = new ArrayList<>();
        for (ModuleNode module : chain) {
            module.walkGraph(visited, visitor);
            instances.addAll(Arrays.asList(module.getInstances()));
            for (InstanceNode item : module.getInstances()) {
                // An inherited statement belongs to the module that wrote it.
                Location at = item.getLocation();
                if (at.source().equals(module.getName().toString()) && isIdentity(item)) {
                    identities.add("{\"target\":" + quote(item.getModule().getName().toString())
                        + ",\"module\":" + quote(at.source()) + ",\"line\":" + at.beginLine()
                        + ",\"column\":" + at.beginColumn() + ",\"end_line\":" + at.endLine()
                        + ",\"end_column\":" + at.endColumn() + "}");
                }
            }
            String name = module.getName().toString();
            TreeNode[] parts = module.getTreeNode().heirs();
            List<String> extended = new ArrayList<>();
            for (TreeNode leaf : leaves(parts[1])) {
                String image = leaf.getImage();
                if (leaf.getKind() != SyntaxTreeConstants.N_Extends
                    && !image.equals("EXTENDS") && !image.equals(",")) {
                    extended.add(quote(image));
                }
            }
            // The body starts after the EXTENDS statement, or after the header.
            Location start = (extended.isEmpty() ? parts[0] : parts[1]).getLocation();
            Location end = parts[parts.length - 1].getLocation();
            List<String> ranges = new ArrayList<>();
            declarations(module.getTreeNode(), ranges);
            List<String> tokens = new ArrayList<>();
            for (TreeNode leaf : leaves(module.getTreeNode())) {
                Location at = leaf.getLocation();
                if (!leaf.getImage().isEmpty() && at.beginLine() == at.endLine()) {
                    tokens.add("[" + at.beginLine() + "," + at.beginColumn() + ","
                        + (at.endColumn() - at.beginColumn() + 1) + "]");
                }
            }
            List<String> operators = new ArrayList<>();
            operators(module.getTreeNode(), operators);
            modules.add("{\"name\":" + quote(name) + ",\"extends\":["
                + String.join(",", extended) + "],\"body_line\":" + start.endLine()
                + ",\"body_column\":" + start.endColumn() + ",\"end_line\":"
                + end.beginLine() + ",\"end_column\":" + end.beginColumn()
                + ",\"declarations\":[" + String.join(",", ranges)
                + "],\"tokens\":[" + String.join(",", tokens)
                + "],\"operators\":[" + String.join(",", operators) + "]}");
            syntaxSites(module.getTreeNode(), name, variables.keySet(),
                definitions.keySet(), sites);
        }
        for (Map.Entry<String, OpDefNode> item : definitions.entrySet()) {
            OpDefNode node = item.getValue();
            TreeNode tree = node.getTreeNode();
            if (tree == null || tree.heirs() == null || tree.heirs().length == 0) {
                continue;
            }
            for (TreeNode leaf : leaves(tree)) {
                if (leaf.getImage().equals(item.getKey())) {
                    sites.add(site(item.getKey(),
                        leaf.getLocation().source(), leaf.getLocation()));
                    break;
                }
            }
        }

        for (LetInNode item : lets) {
            InstanceNode[] nested =
                (InstanceNode[]) privateArray(item, InstanceNode[].class);
            if (nested != null) {
                instances.addAll(Arrays.asList(nested));
            }
        }
        // TLA+ substitutes a declaration that WITH omits by its own name. A
        // rename takes that name away, so the substitution must become explicit.
        List<String> omitted = new ArrayList<>();
        for (InstanceNode item : instances) {
            List<TreeNode> tokens = leaves(item.getTreeNode());
            int index = 0;
            while (!tokens.get(index).getImage().equals("INSTANCE")) {
                index++;
            }
            boolean with = index + 2 < tokens.size()
                && tokens.get(index + 2).getImage().equals("WITH");
            Location at = tokens.get(with ? index + 2 : index + 1).getLocation();
            for (Subst subst : (Subst[]) privateArray(item, Subst[].class)) {
                if (subst.getExprSTN() != null) {
                    continue;
                }
                implicit.add(subst.getExpr());
                if (subst.getExpr() instanceof OpApplNode) {
                    SymbolNode value = ((OpApplNode) subst.getExpr()).getOperator();
                    if (variables.containsValue(value)) {
                        omitted.add("{\"name\":" + quote(subst.getOp().getName().toString())
                            + ",\"value\":" + quote(value.getName().toString())
                            + ",\"module\":" + quote(at.source()) + ",\"line\":" + at.beginLine()
                            + ",\"column\":" + at.beginColumn() + ",\"with\":" + with + "}");
                    }
                }
            }
        }
        for (OpApplNode node : references) {
            if (!implicit.contains(node)) {
                sites.add(site(node.getOperator().getName().toString(),
                    node.getLocation().source(), node.getLocation()));
            }
        }
        System.setOut(stdout);
        List<String> names = new ArrayList<>();
        for (OpDeclNode item : root.getVariableDecls()) {
            names.add(quote(item.getName().toString()));
        }
        List<String> repeated = new ArrayList<>();
        for (String warning : spec.getSemanticErrors().getWarnings()) {
            Matcher match = REPEATED.matcher(warning);
            if (match.find()) {
                repeated.add(quote(match.group(1)));
            }
        }
        stdout.println("{\"root\":" + quote(root.getName().toString())
            + ",\"repeated\":[" + String.join(",", repeated) + "]"
            + ",\"variables\":[" + String.join(",", names) + "]"
            + ",\"modules\":[" + String.join(",", modules)
            + "],\"sites\":[" + String.join(",", sites)
            + "],\"omitted\":[" + String.join(",", omitted)
            + "],\"identity_instances\":[" + String.join(",", identities)
            + "]}");
    }
}
