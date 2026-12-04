PSX CYBERPUNK NEON CITY  v1.0  by Lowbit Lab
============================================================

127 low-poly PS1-style models for a rainy neon night city: a modular 4 m street kit (roads, kerbs, alleys, catwalks), building facades with shopfronts and lit windows,
roofs, stairs, fire escapes and a skybridge, neon signs and holo billboards, street furniture, interiors (noodle bar, bar, cyber clinic, hacker den, capsule hotel, arcade),
hover cars, drones and street junk. Everything stands on a 4 m grid in metres.
24438 triangles for the whole set (26 to 452 per model). One 256 px dithered texture per material, nearest filtering;
neon signs, windows and screens carry an emission channel (glTF emissive).

  street modules 13, street furniture 16, building modules 24, rooftop and tech 9, neon signs 16, lights and holo 8, interiors 19, vehicles 11, props and junk 11

CONTENTS
  Models/GLB/<category>/   one .glb per model, textures embedded
  Models/FBX/<category>/   one .fbx per model, PNG textures next to it
  Models/OBJ/<category>/   one .obj + .mtl per model, PNG textures next to it
  Textures/                256 px PNG textures (tiling surfaces, windows, signs, screens, holo ads)
  CONTENTS.csv             name, category, triangles, size in metres, textures

BUILDING WITH THE 4 m GRID
  Ground modules are 4 x 4 m, underside z = 0, road / alley / plaza top z = 0.2, pavement top z = 0.35 (0.15 m kerb on the -Y side of sidewalk_4m).
  Building wall modules are 4 m wide, 3.6 m tall (one storey), 0.5 m thick; the outside face points to -Y. Put them on the edge of a cell: rot 0 = faces -Y, rot 90 = faces +X, rot 180 = faces +Y,
  rot -90 = faces -X. Stack storeys at z = 3.6 k. storey_slab_4m is the 0.4 m floor / ceiling slab, roof_flat_4m closes the top. Wall-hung pieces (signs, balconies, fire escapes, awnings,
  pipes) have their back on y = 0 and stick out toward -Y: place them on the outer face of a wall module (0.25 m in front of the wall axis).
  The border of every module is exact, so neighbouring modules close without a gap. Props take z from the floor under them.

IMPORT
  Unity   : drag Models/FBX (or GLB with a glTF importer) into Assets; textures are embedded; set the material filter to Point for the PS1 look, import scale 1 = 1 m.
  Godot 4 : copy Models/GLB into the project, open the .glb files as scenes; set the texture filter to Nearest (project setting rendering/textures/default_filters/... or the material).
  Unreal  : import the FBX with 'Import Textures' on, set the texture filter to Nearest, unit scale 100 (centimetres) - the models are modelled in metres.
  Blender : import any GLB / FBX / OBJ.
  The pack contains no shader: perspective-correct texturing, no vertex snapping and no affine warp (low resolution, dither and colour depth are in the textures).

LICENCE
  Use of this pack is governed by the Fab license for this listing.

MODEL LIST

  Street modules
    road_4m                          28 tris   4.00 x  4.00 x  0.21 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    road_line_4m                     26 tris   4.00 x  4.00 x  0.21 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    road_crosswalk_4m                29 tris   4.00 x  4.00 x  0.21 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    road_manhole_4m                 126 tris   4.00 x  4.00 x  0.24 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    road_gutter_4m                   66 tris   4.00 x  4.00 x  0.21 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    sidewalk_4m                      38 tris   4.00 x  4.00 x  0.36 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    sidewalk_corner_4m               77 tris   4.00 x  4.00 x  0.37 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    sidewalk_stairs_4m              192 tris   4.00 x  4.00 x  2.20 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    sidewalk_grate_4m               115 tris   4.00 x  4.00 x  1.68 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    alley_floor_4m                   60 tris   4.00 x  4.00 x  0.20 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    plaza_tile_4m                   118 tris   4.00 x  4.00 x  0.22 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    catwalk_4m                      272 tris   4.00 x  1.57 x  2.26 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)
    catwalk_stairs_4m               304 tris   4.05 x  1.58 x  2.24 m   ground module: centre of the 4 x 4 m footprint, underside z = 0 (road / alley / plaza top z = 0.2, pavement top z = 0.35)

  Street furniture
    street_light                    136 tris   1.73 x  0.34 x  4.54 m   base centre, standing on the floor top, front toward -Y
    street_light_double             202 tris   3.12 x  0.34 x  4.54 m   base centre, standing on the floor top, front toward -Y
    traffic_light                   388 tris   2.62 x  0.60 x  3.60 m   base centre, standing on the floor top, front toward -Y
    bollard_neon                    112 tris   0.31 x  0.31 x  0.95 m   base centre, standing on the floor top, front toward -Y
    bench_metal                     154 tris   1.80 x  0.51 x  0.90 m   base centre, standing on the floor top, front toward -Y
    bus_stop_shelter                170 tris   3.59 x  1.70 x  2.55 m   base centre, standing on the floor top, front toward -Y
    phone_booth                     236 tris   1.10 x  1.10 x  2.85 m   base centre, standing on the floor top, front toward -Y
    vending_machine_drinks          158 tris   0.94 x  0.83 x  2.03 m   base centre, standing on the floor top, front toward -Y
    vending_machine_noodles         158 tris   0.94 x  0.83 x  2.03 m   base centre, standing on the floor top, front toward -Y
    atm_kiosk                        78 tris   0.90 x  0.73 x  2.22 m   base centre, standing on the floor top, front toward -Y
    trash_can                       134 tris   0.51 x  0.51 x  0.94 m   base centre, standing on the floor top, front toward -Y
    dumpster                        188 tris   1.90 x  1.20 x  1.76 m   base centre, standing on the floor top, front toward -Y
    fire_hydrant                    256 tris   0.64 x  0.41 x  0.76 m   base centre, standing on the floor top, front toward -Y
    jersey_barrier                   50 tris   3.00 x  0.60 x  0.85 m   base centre, standing on the floor top, front toward -Y
    traffic_cone                     96 tris   0.40 x  0.40 x  0.65 m   base centre, standing on the floor top, front toward -Y
    street_sign_post                255 tris   0.80 x  0.80 x  3.20 m   base centre, standing on the floor top, front toward -Y

  Building modules
    shopfront_window_4m             138 tris   4.00 x  0.80 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    shopfront_door_4m               176 tris   4.00 x  0.90 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    shopfront_shutter_4m             90 tris   4.00 x  0.82 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_apartment_a_4m           272 tris   4.00 x  0.91 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_apartment_b_4m           248 tris   4.00 x  0.93 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_apartment_c_4m           242 tris   4.00 x  0.60 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_blank_4m                 134 tris   4.00 x  0.87 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_vent_4m                  154 tris   4.00 x  0.90 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_corner_4m                 28 tris   0.80 x  0.80 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_tower_glass_4m            72 tris   4.00 x  0.63 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_tower_dark_4m             72 tris   4.00 x  0.63 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    facade_entrance_4m              202 tris   4.00 x  1.41 x  3.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    cornice_4m                      164 tris   4.00 x  0.50 x  0.60 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    storey_slab_4m                   56 tris   4.00 x  4.00 x  0.40 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    roof_flat_4m                    106 tris   4.00 x  4.00 x  0.96 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    roof_edge_4m                     56 tris   4.00 x  0.62 x  1.00 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    stairs_4m                       306 tris   1.81 x  4.00 x  4.55 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    balcony_4m                      212 tris   4.00 x  1.21 x  1.20 m   wall mount: back face on the wall (y = 0), base at z = 0, sticks out toward -Y
    fire_escape_4m                  212 tris   4.00 x  0.90 x  3.32 m   wall mount: back face on the wall (y = 0), base at z = 0, sticks out toward -Y
    fire_escape_stairs_4m           258 tris   3.99 x  0.91 x  4.56 m   wall mount: back face on the wall (y = 0), base at z = 0, sticks out toward -Y
    awning_4m                        92 tris   4.00 x  1.21 x  0.85 m   wall mount: back face on the wall (y = 0), base at z = 0, sticks out toward -Y
    skybridge_4m                    206 tris   4.00 x  3.00 x  3.35 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    interior_wall_4m                118 tris   4.00 x  0.44 x  3.20 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)
    interior_door_wall_4m            88 tris   4.00 x  1.09 x  3.20 m   wall / slab module: bottom centre on the wall axis, outside face toward -Y (place with rot 90 to face +X, 180 to face +Y, -90 to face -X)

  Rooftop and tech
    ac_unit_roof                    164 tris   2.11 x  0.91 x  1.12 m   base centre, standing on the floor top, front toward -Y
    water_tank_roof                 362 tris   1.94 x  2.05 x  3.65 m   base centre, standing on the floor top, front toward -Y
    antenna_mast                    224 tris   2.43 x  2.43 x  7.29 m   base centre, standing on the floor top, front toward -Y
    satellite_dish                  208 tris   1.70 x  1.03 x  2.02 m   base centre, standing on the floor top, front toward -Y
    vent_stack                      174 tris   0.84 x  0.84 x  2.73 m   base centre, standing on the floor top, front toward -Y
    roof_hut                        116 tris   2.90 x  3.25 x  3.46 m   base centre, standing on the floor top, front toward -Y
    pipe_run_4m                     202 tris   4.00 x  0.36 x  0.84 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    cable_bundle_4m                 268 tris   3.90 x  0.17 x  1.21 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    power_pole                      348 tris   6.30 x  0.91 x  7.60 m   base centre, standing on the floor top, front toward -Y

  Neon signs
    neon_sign_noodles               162 tris   2.63 x  0.35 x  1.65 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_ramen_v               156 tris   0.86 x  0.48 x  1.73 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_hotel_v               170 tris   0.93 x  0.48 x  1.76 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_clinic                122 tris   1.75 x  0.17 x  1.81 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_arcade                122 tris   1.95 x  0.17 x  1.81 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_pawn                  254 tris   1.55 x  0.68 x  1.87 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_24h                   134 tris   1.64 x  0.30 x  1.34 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_open                   98 tris   1.15 x  0.43 x  0.96 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_vr_lounge             146 tris   1.90 x  0.35 x  1.58 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_cyber_mods            218 tris   1.94 x  0.19 x  1.40 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_tech                  144 tris   1.55 x  0.17 x  1.67 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_capsule_inn           178 tris   1.75 x  0.22 x  1.73 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_data_haven            158 tris   2.02 x  0.17 x  1.86 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_parking               134 tris   0.85 x  0.48 x  1.95 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_exit                  154 tris   1.15 x  0.16 x  1.44 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_sign_warning               190 tris   1.20 x  0.20 x  1.74 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)

  Lights and holo
    holo_billboard_sunset           388 tris   3.43 x  0.97 x  6.01 m   base centre, standing on the floor top, front toward -Y
    holo_billboard_cola             392 tris   3.43 x  1.17 x  6.01 m   base centre, standing on the floor top, front toward -Y
    holo_billboard_corp             436 tris   3.43 x  2.52 x  6.01 m   base centre, standing on the floor top, front toward -Y
    holo_billboard_chip             388 tris   3.43 x  0.97 x  6.01 m   base centre, standing on the floor top, front toward -Y
    giant_screen_4m                 166 tris   4.42 x  0.45 x  3.10 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    neon_tube_4m                    220 tris   4.00 x  0.17 x  0.76 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    light_strip_4m                  108 tris   4.00 x  0.07 x  0.35 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    floodlight_post                 152 tris   2.00 x  0.88 x  5.80 m   base centre, standing on the floor top, front toward -Y

  Interiors
    noodle_counter_4m               362 tris   4.00 x  0.83 x  2.48 m   base centre, standing on the floor top, front toward -Y
    stool_noodle                    132 tris   0.44 x  0.44 x  0.65 m   base centre, standing on the floor top, front toward -Y
    bar_stool_neon                  168 tris   0.50 x  0.50 x  1.04 m   base centre, standing on the floor top, front toward -Y
    table_small_metal               118 tris   0.70 x  0.71 x  0.85 m   base centre, standing on the floor top, front toward -Y
    booth_seat                      122 tris   2.02 x  0.60 x  0.98 m   base centre, standing on the floor top, front toward -Y
    kitchen_range_hood              218 tris   1.40 x  0.93 x  2.95 m   base centre, standing on the floor top, front toward -Y
    fridge_drinks                    92 tris   0.81 x  0.78 x  1.95 m   base centre, standing on the floor top, front toward -Y
    bar_counter_4m                  240 tris   4.00 x  0.82 x  1.36 m   base centre, standing on the floor top, front toward -Y
    clinic_chair_surgical           182 tris   0.92 x  2.04 x  1.23 m   base centre, standing on the floor top, front toward -Y
    surgical_light                  224 tris   0.76 x  1.50 x  2.09 m   base centre, standing on the floor top, front toward -Y
    server_rack                      82 tris   0.70 x  0.97 x  2.12 m   base centre, standing on the floor top, front toward -Y
    terminal_desk                   234 tris   1.60 x  0.75 x  1.17 m   base centre, standing on the floor top, front toward -Y
    monitor_wall                    122 tris   2.90 x  0.10 x  2.25 m   wall mount: back face at the wall, base at z = 0 (hang at the height you want)
    desk_chair                      176 tris   0.65 x  0.65 x  1.05 m   base centre, standing on the floor top, front toward -Y
    capsule_bed_pod                 176 tris   1.02 x  2.27 x  1.10 m   base centre, standing on the floor top, front toward -Y
    bunk_bed                        228 tris   2.10 x  1.01 x  1.70 m   base centre, standing on the floor top, front toward -Y
    sofa_worn                       134 tris   2.01 x  0.92 x  0.90 m   base centre, standing on the floor top, front toward -Y
    arcade_cabinet_a                142 tris   0.70 x  0.97 x  1.80 m   base centre, standing on the floor top, front toward -Y
    arcade_cabinet_b                244 tris   0.85 x  1.04 x  1.80 m   base centre, standing on the floor top, front toward -Y

  Vehicles
    hover_car_sedan                 352 tris   1.93 x  4.44 x  1.42 m   base centre, standing on the floor top, front toward -Y
    hover_car_coupe                 316 tris   1.93 x  4.30 x  1.36 m   base centre, standing on the floor top, front toward -Y
    hover_taxi                      344 tris   1.93 x  4.44 x  1.62 m   base centre, standing on the floor top, front toward -Y
    police_cruiser                  376 tris   1.93 x  4.44 x  1.61 m   base centre, standing on the floor top, front toward -Y
    hover_van                       364 tris   2.00 x  4.95 x  2.50 m   base centre, standing on the floor top, front toward -Y
    cargo_hauler                    452 tris   2.46 x  8.16 x  3.00 m   base centre, standing on the floor top, front toward -Y
    motorbike_neon                  340 tris   0.81 x  2.32 x  1.14 m   base centre, standing on the floor top, front toward -Y
    scooter                         244 tris   0.50 x  1.55 x  1.03 m   base centre, standing on the floor top, front toward -Y
    delivery_drone                  354 tris   1.47 x  1.54 x  0.82 m   base centre, standing on the floor top, front toward -Y
    security_drone                  324 tris   1.00 x  0.91 x  1.50 m   base centre, standing on the floor top, front toward -Y
    noodle_cart                     386 tris   1.90 x  2.29 x  2.41 m   base centre, standing on the floor top, front toward -Y

  Props and junk
    barrel_blue                     164 tris   0.57 x  0.57 x  1.00 m   base centre, standing on the floor top, front toward -Y
    barrel_hazard                   136 tris   0.57 x  0.57 x  1.00 m   base centre, standing on the floor top, front toward -Y
    crate_plastic                   270 tris   0.70 x  0.56 x  0.67 m   base centre, standing on the floor top, front toward -Y
    cardboard_boxes                  98 tris   2.01 x  1.41 x  1.05 m   base centre, standing on the floor top, front toward -Y
    trash_bags                      274 tris   1.35 x  1.10 x  0.55 m   base centre, standing on the floor top, front toward -Y
    trash_heap                      314 tris   2.07 x  1.73 x  1.16 m   base centre, standing on the floor top, front toward -Y
    cable_reel                      208 tris   0.75 x  1.42 x  0.98 m   base centre, standing on the floor top, front toward -Y
    generator_small                 234 tris   1.05 x  0.62 x  1.14 m   base centre, standing on the floor top, front toward -Y
    shipping_container_4m           224 tris   2.40 x  4.11 x  2.60 m   base centre, standing on the floor top, front toward -Y
    market_stall                    264 tris   3.00 x  2.04 x  2.41 m   base centre, standing on the floor top, front toward -Y
    tent_shack                      224 tris   2.80 x  2.22 x  1.90 m   base centre, standing on the floor top, front toward -Y
