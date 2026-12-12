
typeside Labels = literal {
    types Key
    constants p1 p2 p3 p4 p5 : Key
}
schema Raw = literal : Labels {
    entities SourcePerfume
    attributes sourceKey : SourcePerfume -> Key
}
schema Catalog = literal : Labels {
    entities Fragrance
    attributes catalogKey : Fragrance -> Key
}
mapping ImportCatalog = literal : Raw -> Catalog {
    entity SourcePerfume -> Fragrance
    attributes sourceKey -> catalogKey
}
instance Snapshot = literal : Raw {
    generators r1 r2 r3 r4 r5 : SourcePerfume
    equations sourceKey(r1) = p1 sourceKey(r2) = p2 sourceKey(r3) = p3 sourceKey(r4) = p4 sourceKey(r5) = p5
}
instance Migrated = sigma ImportCatalog Snapshot
command WriteResult = export_csv_instance Migrated "migration-output"
