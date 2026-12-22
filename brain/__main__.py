"""
Entry point: build the full CNS connectome, validate it, and export the 3-D atlas.

Run with ``python -m brain`` from the project root.
"""
from .builder import CnsGraphBuilder


def main():
    # יצירת מופע של בונה הגרף
    b = CnsGraphBuilder()

    # 1. בניית כל המערכות (Pipelines)
    print("Building neural pathways...")
    b.build_visual_pathway_bilateral()
    b.build_auditory_pipeline()
    b.build_motor_pipeline()
    b.build_somatosensory_pipeline()
    b.build_limbic_system()
    b.build_higher_cortical_areas()
    b.build_basal_ganglia()
    b.build_cerebellar_system()
    b.build_autonomic_endocrine_system()
    b.build_aras_neuromodulators()
    b.build_sensory_and_pain_systems()
    b.build_spinothalamic_pathway()
    b.build_csf_and_gating_systems()
    b.build_cranial_motor_system()
    b.build_trigeminal_pathway()
    b.build_connectivity_patches()
    b.build_functional_system_patches()
    b.build_atlas_v1_corrections()
    b.build_atlas_v2_corrections()

    # 2. אימות תקינות הגרף
    b.verify_connectedness()

    # 3. הצגת סטטיסטיקה של הקודקודים
    b.report_bilateral_stats()

    # 4. אכיפת סימטריה ואימות לפני הייצוא
    print("\nEnforcing symmetry...")
    b.enforce_symmetry()

    print("Assigning anatomical positions...")
    b.assign_anatomical_positions()

    print("\nVerifying symmetry...")
    b.verify_symmetry()

    print("\nVerifying edge symmetry...")
    b.verify_edge_symmetry()

    print("\nVerifying no forbidden edges...")
    b.verify_no_forbidden_edges()

    print("\nValidating graph connectivity (ghost-sink audit)...")
    b.validate_graph_connectivity()

    print("\nAuditing per-system internal connectivity...")
    b.validate_system_connectivity()

    # 5. יצירת האטלס התלת-ממדי כקובץ HTML
    output_filename = "cns_complete_atlas.html"
    b.generate_interactive_html(output_filename)

    print(f"\n[+] Success! The atlas has been generated: {output_filename}")
    print("[+] You can now open this file in any web browser.")


if __name__ == "__main__":
    main()
