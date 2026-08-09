// Diagrama ER basado en la exportación de datos de Wahapedia (CSV)

Table Factions {
  id varchar [pk]
  name varchar
  link varchar
}

Table Sources {
  id varchar [pk]
  name varchar
  type varchar
  edition varchar
  version varchar
  errata_date varchar
  errata_link varchar
}

Table Datasheets {
  id varchar [pk]
  name varchar
  faction_id varchar [ref: > Factions.id]
  source_id varchar [ref: > Sources.id]
  legend varchar
  role varchar
  loadout text
  transport text
  virtual varchar
  leader_head text
  leader_footer text
  damaged_w varchar
  damaged_description text
  link varchar
}

Table Abilities {
  id varchar [pk]
  name varchar
  legend varchar
  faction_id varchar [ref: > Factions.id]
  description text
}

Table Detachment_Abilities {
  id varchar [pk]
  faction_id varchar [ref: > Factions.id]
  name varchar
  legend varchar
  description text
  detachment varchar
}

Table Enhancements {
  id varchar [pk]
  faction_id varchar [ref: > Factions.id]
  name varchar
  cost int
  detachment varchar
  legend varchar
  description text
}

Table Stratagems {
  id varchar [pk]
  faction_id varchar [ref: > Factions.id]
  name varchar
  type varchar
  cp_cost varchar
  legend varchar
  turn varchar
  phase varchar
  detachment varchar
  description text
}

Table DS_Abilities {
  datasheet_id varchar [ref: > Datasheets.id]
  line int
  ability_id varchar [ref: > Abilities.id]
  model varchar
  name varchar
  description text
  type varchar
  parameter varchar
}

Table DS_Detachment_Abilities {
  datasheet_id varchar [ref: > Datasheets.id]
  detachment_ability_id varchar [ref: > Detachment_Abilities.id]
}

Table DS_Enhancements {
  datasheet_id varchar [ref: > Datasheets.id]
  enhancement_id varchar [ref: > Enhancements.id]
}

Table DS_Keywords {
  datasheet_id varchar [ref: > Datasheets.id]
  keyword varchar
  model varchar
  is_faction_keyword boolean
}

Table DS_Leader {
  leader_id varchar [ref: > Datasheets.id]
  attached_id varchar [ref: > Datasheets.id]
}

Table DS_Model_Costs {
  datasheet_id varchar [ref: > Datasheets.id]
  line int
  description text
  cost varchar
}

Table DS_Models {
  datasheet_id varchar [ref: > Datasheets.id]
  line int
  name varchar
  M varchar
  T varchar
  Sv varchar
  inv_sv varchar
  inv_sv_descr varchar
  W varchar
  Ld varchar
  OC varchar
  base_size varchar
  base_size_descr varchar
}

Table DS_Options {
  datasheet_id varchar [ref: > Datasheets.id]
  line int
  button varchar
  description text
}

Table DS_Stratagems {
  datasheet_id varchar [ref: > Datasheets.id]
  stratagem_id varchar [ref: > Stratagems.id]
}

Table DS_Unit_Comp {
  datasheet_id varchar [ref: > Datasheets.id]
  line int
  description text
}

Table DS_Wargear {
  datasheet_id varchar [ref: > Datasheets.id]
  line int
  line_in_wargear int
  dice varchar
  name varchar
  description text
  range varchar
  type varchar
  A varchar
  BS_WS varchar
  S varchar
  AP varchar
  D varchar
}

Table Last_Update {
  last_update varchar
}
