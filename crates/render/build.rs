//! Lists the model files, so that adding one needs no other change.
use std::path::Path;

fn main() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("assets/models");
    println!("cargo:rerun-if-changed={}", root.display());
    let mut found = vec![];
    for group in std::fs::read_dir(&root).into_iter().flatten().flatten().filter(|g| g.path().is_dir()) {
        println!("cargo:rerun-if-changed={}", group.path().display());
        for f in std::fs::read_dir(group.path()).unwrap().flatten().filter(|f| f.path().extension().is_some_and(|e| e == "glb")) {
            let stem = f.path().file_stem().unwrap().to_string_lossy().into_owned();
            println!("cargo:rerun-if-changed={}", f.path().display());
            found.push((group.file_name().to_string_lossy().into_owned(), stem, f.path()));
        }
    }
    found.sort();
    let rows: String = found.iter().map(|(g, n, p)| format!("    ({g:?}, {n:?}, include_bytes!({:?})),\n", p.display().to_string())).collect();
    let out = Path::new(&std::env::var("OUT_DIR").unwrap()).join("model_files.rs");
    std::fs::write(out, format!("pub static FILES: &[(&str, &str, &[u8])] = &[\n{rows}];\n")).unwrap();
}
