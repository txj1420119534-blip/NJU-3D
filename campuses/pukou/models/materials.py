"""Short material tokens, sRGB reference colours and shader classes."""

COLORS = {
    "porcelain":"d4d3cc", "pale":"e3ddce", "pearl":"ebe9e0", "stone":"bcbab1", "slate":"7b8282",
    "clad":"c5c6c4", "wall":"dbd7c8", "sand":"d8c7ae", "cool":"abaea8",
    "smoke":"85837d", "socle":"756955", "seam":"90958f", "rust":"844335", "brick":"a65a42",
    "tile":"754333", "terra":"ac5741", "copper":"68564a", "brass":"a48253", "gold":"b79655",
    "teal":"35656a", "bronze":"595145", "iron":"313c41", "chrome":"9ba6a3", "rail":"666c70",
    "metal":"c7c8c0", "dark":"2a3235", "ink":"272728", "logo":"403f3f", "reflect":"58787b",
    "glass":"28535b", "green_glass":"427479", "frost":"779b99", "sky_glass":"8eadaa",
    "pane0":"314449", "pane1":"41585e", "pane2":"5b7075", "pane3":"6d797a", "pane4":"888a84",
    "cloth":"f4ebce", "interior":"887567", "timber":"835739", "wood":"6d4c34", "seat":"5f3030",
    "mahogany":"602e24","red":"a22422","azalea":"c87b90", "black":"202326", "leather":"3c2925",
    "sandstone":"beb2a1", "plaza":"bdb3a1", "plaza2":"b5aca0", "stair":"b6aaa0", "pitch":"b7ae9e",
    "walk":"afa693", "light_walk":"c8bea9", "edge":"b4afa0", "cinder":"887d6c", "unlit":"414243",
    "asphalt":"595b5a","service":"8d897c", "tar":"424343", "concrete":"a49e8f", "paint":"e5ddc4",
    "clay":"9c5a4d", "track":"a25041","turf":"5c824b", "stripe":"6b9056", "rubber":"4d8677",
    "dirt":"826d50", "base":"ae9674", "water":"406d70", "foam":"91aca1", "peat":"554936",
    "turf0":"888f56", "turf1":"7e8f52", "turf2":"6f8650", "turf3":"95a265", "turf4":"9ba468",
    "grass":"8d994f", "hedge":"476236", "hedge2":"6e7337", "bark":"574737", "whitewash":"d5cbb6",
    "reed":"7f8d49", "soil":"67583e", "rock":"807b72", "granite":"aeaca5", "lily":"688636",
    "culm":"6d7e50","culm_dark":"4b6044","joint_culm":"9f9e72",
    "bamboo":"798644", "lemon":"bfbd6a", "pine":"364f3e", "mint":"7c9f57",
    "rose":"b97c81", "lilac":"968da4", "honey":"bc9363", "yellow":"cf9d39", "blush":"d49c75",
    "car_gray":"5c6567", "car_blue":"364556", "car_green":"445748", "car_red":"842e26",
    "tread":"272728", "beam":"f9edbe", "white":"eeeade", "blue":"385271", "denim":"3b4b62",
    "ginger":"b06737", "poppy":"b33326", "skin":"b17856", "hair":"302a27", "ivory":"f2f0e4",
    "oak":"c99656", "desk_edge":"a4723b", "paper":"d5dfe0", "drape":"7f1719",
    "silver":"727471", "chalk":"eef1eb", "algae":"263d39", "duct":"7f807d",
    "birch":"dfc8a4", "maple":"dcb47b", "screen_idle":"39394b", "oak_light":"e4bc70",
    "ash1":"c3c3c1","ash2":"c9c8c5","ash3":"c6c5c1","granite_wet":"72736c",
    "outer":"818964","woodland":"6d805d","ridge":"526a55",
    "sandbed":"b2ad9b","schist":"89877c","gneiss":"999992",
    "bluebrick0":"77746f","bluebrick1":"797875","bluebrick2":"83807e",
    "bluebrick3":"6a6b64","bluebrick4":"7c7c72","joint":"555548",
    "flag0":"88807c","flag1":"837b76","flag2":"89847f","flag3":"7c7873",
    "marble_warm":"ded9ce","marble_cap":"eae5da","foundation":"827766",
    "ochre_type":"98512b","carving":"8f7967","aggregate":"93897b",
    "curtain":"638b93","clerestory":"accdd0","lintel":"c0bcb4","weatherbar":"958f87",
    "brushed":"ccd2d0","shadowline":"505352","chrome_edge":"62665f","mirror":"f1f3ed",
    "pink_granite":"b8a18e","brown_granite":"a08d7d","tactile_gray":"88847f",
    "terrace_sand":"a29182","terrace_rose":"a69281","terrace_tan":"a18e80",
    "charcoal":"474741","oxblood":"8f2d30","felt":"823634","fawn":"c7b3a1",
    "far":"adb0a8", "far_shade":"929c9c", "grid":"a3a59d", "shade":"696e64",
    "alabaster":"e9e7de","dryjoint":"b5afa4",
    "flag_light":"a5a298","flag_dusk":"96948f","flag_grey":"9c9b93","flag_hint":"a3a09a",
    "shell":"d6d6cf","cap_warm":"d8d3c5","cap_cold":"cbd0cd","roof_rust":"bd7555",
    "bleached":"c98563","roof_dark":"ab6e57","wheat":"e8dcc2","sign_gold":"c69c35",
    "court_green":"318c6b","court_yellow":"edb136","court_net":"645454",
    "court_table":"287399","court_floor":"b67543","court_boards":"ad6836",
    "court_wood":"bf7f43","court_red":"962947","blue_rubber":"424849",
    "runoff":"354e42","track_a":"a95345","track_b":"b25948",
    "bright_gold":"f1cf65", "tube_light":"f1f4ee",
    "red_lacquer":"b54b38", "lacquer_shadow":"883629", "weathered_ink":"372e32",
    "pale_script":"b6d9df", "cyan_pottery":"417894", "blue_stone":"717372",
    "sprint_outer":"984b40","sprint_inner":"a35549","track_ext":"85443b",
    "pit_apron":"bba07b","pit_sand":"c9ae84","pit_shade":"bfa47c","pit_light":"d2b98b",
    "board_rim":"c9c9b9","field_line":"ede7d9","field_fade":"b5a898",
}
LEAVES = (
    ("304f32","415f37","4d6c35","739447","789e4a"),
    ("3b532d","577333","66813a","839c4b","a6b863"),
    ("304137","3b5543","4f6844","637d47","7d9454"),
    ("584825","796332","8c8434","b9a944","d9ba66"),
    ("455728","647033","778638","9b9d3d","b7ae53"),
    ("604730","815733","9e6c3d","c68652","d99a64"),
    ("583729","704035","893830","a55331","bf6840"),
    ("42322b","5c3f33","774736","996749","ab8158"),
)
for j in range(12):
    colors=zip((129,137,100),(82,106,85))
    COLORS[f"terrain{j}"]="".join(f"{round(a+(b-a)*j/11):02x}" for a,b in colors)


for j,leaf in enumerate(LEAVES):
    for k,col in enumerate(leaf):
        COLORS[f"leaf{j}_{k}"] = col

# Preserve historic compact material indices for comparisons against P22.
COLORS.update(white_tile="e7e0d1",cool_tile="d6d3cb",site_mesh="39bcdc",membrane="797773")
COLORS.update(running_tile="deddd9")
COLORS.update(dining_ceramic="c8662e",dining_reveal="ae5027",marble_buff="e4d3b6",
              bitumen="48474d",tray_green="387d67",menu_brown="6d4131",buff_glass="908f7b")

COLORS.update(rose_band="c4806d",claret_band="923f38",rose_eave="b56251",
              muted_eave="876e65",pale_band="c2a08b",bay_glass="617881",
              ivory_tile="eee7d5",facade_grey="dbdbd8",court_railing="453d39",
              gunmetal="566166",dove="a0b0b8",gable_red="b34a34")
COLORS.update(turf_pale="b8a87c",turf_summer="b0a174",turf_straw="a49a6a",
              turf_dormant="a19770",turf_ash="958c60",turf_dust="918c58")


COLORS.update(pond_brown="77513d",pond_mud="534c37",pond_mosaic="9f9786",pond_foliage="47492a")
COLORS.update(lotus_deep="40734c",lotus_mid="769451",lotus_light="89a960",
              lotus_olive="6a833e",lotus_warm="bd9b4e",lotus_pale="ecc5cb",
              lotus_rose="ed86a1",lotus_pink="d75278",lotus_vein="bfcc76",
              pebble_path="bbae94",deck_brick="ad7966",deck_tile="646058",
              lake_green="51694f",deck_seam="57524d",lake_rail="594640")


COLORS.update(awning_wine="74383b",awning_lip="673636",dorm_sign="394849",door_ochre="815044")
COLORS.update(hex0="ada08f",hex1="b1a495",hex2="a99c8a",hex3="b6a898",hex_key="cdb98d",
              hex_coral="a1645b",hex_lake="985d57",hex_fill="938776",terracotta="a55143")
COLORS.update(jade_roof="345854",jade_lite="52756b",jade_ridge="264946",jade_shadow="2b4b48",
              plum_stone="88503e",pavilion_sill="505259",rose_column="d5a69d",chestnut="553427",
              chaise="56322a",satin_wood="382626",fret_gold="af8855")
COLORS.update(cast_oxide="48483e",fresh_cast="545548",wax_cast="626054",
              warm_grain="997757",grain_joint="6e523d",brown_speck="9c7954",
              green_type="84a891",wood_pillar="b92c23",wood_jet="252020",
              cloth_cool="8c9abe",cloth_light="d1d2cf",rim_jet="3a3635")
COLORS.update(porphyry="8a685c",porphyry_lite="927467",porphyry_grey="876e62",
              porphyry_worn="ab8976",porphyry_face="c4a58c")

COLORS.update(checker_red="96584b",checker_rose="a86454",checker_grit="aa927f",
              checker_fawn="af9481",checker_cool="b6ba9f",checker_dust="aca68e",
              flamed_granite="8a827e",flamed_grey="89807c",flamed_face="8a817c",
              tile_maroon="a0443d",tile_grout="cbb9a7",gilt="dfb443",tile_dark="4c413b",
              weatherboard="d9cdbb",bracket="7b786e",tile_amber="bb865f")


COLORS.update(slope_fawn="b09485",slope_sand="b49a89",slope_ochre="a78779",
              slope_sun="b89e89",slope_soot="5c5452",slope_dark="544e4e",
              slope_plum="924a43",slope_patch="a1574d",slope_rose="af685e",
              slope_red="ba5445",slope_scarlet="b14d43",slope_drain="70504b",
              tile_grey="c5b6a5",tile_cream="e2d9c1",tile_brown="a88e72",
              service_duct="ede2c7",guide_blue="2c3d72",collector="333345",
              collector_sky="434456",collector_edge="a3acb0")

COLORS.update(canopy_cyan="438f9f",canopy_weathered="6998a2",canopy_rib="9fbac0",
              canopy_tin="b1c1c9",canopy_oxide="847264",canopy_slip="62686a")

COLORS.update(trunk_ash="8c856a",trunk_chalk="a49b7f",trunk_grey="776e5c",
              trunk_olive="746e4f",trunk_brown="63523f",trunk_lime="d4d4c0")
COLORS.update(clinic_plaster="ffe7b3",clinic_fascia="ebe8dc",clinic_brown="765f51")


def style(label):
    # These slabs carry their own draped joints. Use the granular
    # base without a second, world-aligned grid of artificial cuts.
    if label in {"quad_dark","quad_mullion","quad_hinge","quad_tin","quad_copper"}:return "alloy"
    if label.startswith("quad_pane"):return "window"
    if label.startswith("quad_floor"):return "concrete"
    if label.startswith("quad_"):return "wall"
    if label in {"post_skin","post_blue"}:return "alloy"
    if label.startswith(("verge_","bays_")):return "asphalt"
    if label.startswith("star_"):return "wall"
    if label in ("hall_frame","hall_lead","hall_bronze"):return "alloy"
    if label.startswith("hall_"):return "concrete"
    if label in ("load_sash","load_rose"):return "alloy"
    if label in ("load_glass","load_frost"):return "window"
    if label.startswith("load_"):return "wall"
    if label.startswith("bud_"):return "leaf"
    if label.startswith(("hill_soil","hill_moss","hill_mulch")):return "grass"
    if label.startswith("hill_"):return "concrete"
    if label in {"rear_teal","rear_paint","rear_jamb","rear_wire","rear_handle",
                 "rear_mesh","rear_sash","rear_bead"}:return "alloy"
    if label in {"rear_haze","rear_pane","rear_vent"}:return "window"
    if label in {"rear_concrete","rear_stone"}:return "concrete"
    if label.startswith("rear_"):return "wall"
    if label=="lawn_path":return "paver"
    if label in {"lawn_aluminium","lawn_slat","lawn_strip"}:return "alloy"
    if label.startswith("lawn_"):return "wall"
    if label in {"lake_green","yun_pool"}:return "water"
    if label in ("coach_pane","coach_wind"):return "window"
    if label.startswith("coach_"):return "alloy"
    if label in {"yun_sash","yun_louvre","yun_silver","yun_rail"}:return "alloy"
    if label in {"yun_deep","yun_green","yun_blue","yun_cloud","yun_frost",
                 "yun_blind","yun_attic","yun_small","yun_glass"}:return "window"
    if label.startswith("yun_"):return "wall"
    if label in {"seven_tint","seven_fold","seven_frame"}:return "alloy"
    if label in {"seven_glass","seven_daylight"}:return "window"
    if label.startswith("seven_step") or label in {"seven_stair","seven_floor"}:return "paver"
    if label.startswith("seven_"):return "wall"
    if label.startswith("clinic_"):return "wall"
    if label.startswith("scholar_"):
        return "alloy" if label in ("scholar_cast","scholar_rim","scholar_oxide") else "wall"
    if label in ("terrazzo","gallery_stone"):return "wall"
    if label.startswith("cap_slab"):return "concrete"
    if label.startswith(("surf_","key_","nets_hard","nets_red","nets_mint")):return "asphalt"
    if label.startswith("rig_") or label in ("hoop_green","rim_red"):return "alloy"
    if label.startswith("trunk_"):return "concrete"
    if label.startswith("retaining_"):return "wall"
    if label.startswith("canopy_"):return "alloy"
    if label.startswith("slope_"):return "ceramic"
    if label in ("guide_blue","collector_edge"):return "alloy"
    if label in ("collector","collector_sky"):return "ceramic"
    if label in ("tile_grey","tile_cream","tile_brown","service_duct"):return "wall"
    if label=="gilt":return "alloy"
    if label=="weatherboard":return "wall"
    # The skew strips carry modelled joints. Use the subtle mineral
    # grain without a second square paving grid in the native renderer.
    if label.startswith("flame_"):return "wall"
    if label.startswith(("checker_","flamed_")):return "paver"
    if label in {"cast_oxide","fresh_cast","wax_cast","rim_jet"}:return "alloy"
    if label in {"warm_grain","brown_speck"}:return "wall"
    if label in {"wood_pillar","wood_jet"}:return "wood"
    if label.startswith("jade_"):return "ceramic"
    if label in {"satin_wood","chestnut","chaise"}:return "wood"
    if label in {"rose_column","pavilion_sill","plum_stone"}:return "wall"
    if label=="door_ochre":return "wood"
    if label=="dorm_sign":return "alloy"
    if label in ("awning_wine","awning_lip"):return "ceramic"
    if label.startswith("lotus_"):return "leaf"
    if label in {"pebble_path","deck_brick","deck_tile"}:return "paver"
    if label=="lake_rail":return "alloy"
    if label in ("rose_band","claret_band","ivory_tile","facade_grey","pale_band"):return "ceramic"
    if label in ("rose_eave","muted_eave","gable_red"):return "wall"
    if label=="bay_glass":return "window"
    if label in ("court_railing","gunmetal","dove"):return "alloy"
    if label in {"dining_ceramic","dining_reveal","marble_buff"}:return "wall"
    if label=="buff_glass":return "window"
    if label=="running_tile":return "courses"
    if label in ("white_tile","cool_tile"):return "ceramic"
    if label=="curtain":return "curtain"
    if label=="clerestory":return "window"
    if label in {"brushed","mirror","chrome_edge","sign_gold","bright_gold"}:return "alloy"
    if label in ("tube_light","led_red"):return "beam"
    if label in {"court_floor","court_boards","court_wood","red_lacquer","lacquer_shadow"}:return "wood"
    if label in {"shell","cap_warm","cap_cold","roof_rust","bleached","roof_dark","wheat"}:
        return "wall"
    if label.startswith("terrace_") or label in {"pink_granite","brown_granite","tactile_gray","fawn"}:
        return "paver"
    if label.startswith("leaf") or label in {"hedge","hedge2","pine","lily","reed","bamboo"}:
        return "leaf"
    if label.startswith("pane") or label in {"reflect","frost","sky_glass"}:
        return "window"
    if label in {"glass","green_glass"}:
        return "glass"
    if label in {"iron","chrome","brass","metal","gold","rail","logo","bronze","silver",
                  "steel_sheet","sheet_fade"}:
        return "alloy"
    if label.startswith(("terrain","turf")) or label in {"grass","soil","dirt","peat","outer","woodland","ridge"}:
        return "grass"
    if label.startswith(("flag","bluebrick","hex")) or label=="terracotta":return "paver"
    if label in {"plaza","plaza2","stair","walk","pitch","light_walk"}:
        return "paver"
    if label in {"alabaster","marble_warm","marble_cap","ash1","ash2","ash3","clad","wall","porcelain","pearl","pale","cool","sand","stone"}:
        return "wall"
    if label in {"wood","timber","oak","desk_edge","mahogany","birch","maple","oak_light"}:
        return "wood"
    if label.startswith(("nets_render","nets_skirt","mural_")):return "wall"
    if label in {"concrete","aggregate","service","tar","cinder","membrane","bitumen"}:
        return "concrete"
    if label in {"water","asphalt","beam"}:
        return label
    return "matte"


COLORS.update(lanshan_blue="2d6fb9")
COLORS.update(steel_sheet="748eb8",sheet_fade="909fc1")
COLORS.update(rig_green="227356",rig_fade="429276",rig_yellow="f4c63a",
              rig_dark="38433e",rig_grey="7f9989",mat_a="303139",
              mat_b="34353a",mat_c="2c2e34",mat_d="393c40")
COLORS.update(hoop_green="28a451",rim_red="da5431")
COLORS.update(surf_0="398c71",surf_1="42896e",surf_2="4d856f",surf_3="58836f",
              surf_4="658477",surf_5="748677",surf_6="747e72",surf_7="677568",
              surf_8="58665d",surf_9="53645a",surf_rim="557866",surf_trim="726f61",
              surf_gray="909184",surf_old="8a8c84",surf_light="a9a99e",surf_joint="707470",
              key_0="c4523d",key_1="c45b46",key_2="bb6152",key_3="ad6a5a",key_4="916f5f")
COLORS.update(nets_hard0="515c54",nets_hard1="536058",nets_hard2="56655c",
              nets_hard3="58685d",nets_hard4="5b6a60",nets_red0="aa594e",nets_red1="af5e52",
              nets_red2="b26055",nets_red3="b66458",nets_red4="bb685c",
              nets_mint1="80a899",nets_mint2="83ab9d",nets_pink="d2b9a0",
              nets_stripe="e1e2d7",nets_past="afb2a2",nets_skirt="81878b",
              nets_render="c3c3bd",nets_post="315345",nets_wire="34433b",
              nets_cable="252f2c",nets_clamp="62746a",nets_tape="eeebe2")
COLORS.update(seat_lemon="ecbf44",seat_ochre="e6ac35",mural_grey="b5bfbd",
              mural_lime="86a489",mural_teal="7daeb4",mural_blue="7493ae",
              mural_sun="b6b286",mural_pale="cbd2cc")
COLORS.update(canopy_bay="478984",canopy_fold="7ca9a1",canopy_straw="dbc77e",canopy_zinc="efe1ab")

COLORS.update(retaining_mortar="c6bfb4",retaining_slate="7c7c81",
              retaining_brown="847b73",retaining_dark="6a686f",retaining_grey="898887",
              retaining_sand="99938b")

COLORS.update(terrazzo="aaa290",gallery_stone="acaaa2",cap_slab="8b8376",
              cap_slab1="756e65",cap_slab2="968d7d",cap_slab3="817e78",cap_slab4="9c9483")

COLORS.update(karst_stone="9e998e",karst_band="908a80",karst_base="6f675a",
              karst_light="aba699",jasper_red="743f36",jasper_rim="ab7560")

COLORS.update(scholar_cast="624f47",scholar_rim="715f54",scholar_oxide="453933",
              scholar_stone="494346",scholar_joint="2f3034",scholar_polish="655c5e")

COLORS.update(signal_go="31e3a1",signal_stop="ff3634",signal_idle="2c3034")

COLORS.update(bath_render="e3dbca",ridge_glaze="713d3b",charcoal_felt="4f5051",
              bath_shade="bec4ba",bath_card="9bc5d9",barber="9985fc",barber_dark="534584",bath_runoff="cfc5b3",
              under_eave="b7b3a8",wet_bay="9e998c",bath_fence="448f8c",
              worn_cream="d9cfbc")

COLORS.update(seven_face="e5dbbd",seven_return="d8caa6",seven_band="bf674b",
              seven_ledge="a65442",seven_soffit="eee7d6",seven_floor="cabda6",
              seven_stair="cdc7b9",seven_roof="928b7c",seven_reveal="c3b59b",
              seven_frame="cec7ae",seven_glass="859594",seven_daylight="b1c4b5",
              seven_tint="2793aa",seven_fold="3ba6ba",seven_menu="ad334a",
              seven_step1="bd8069",seven_step2="c58a75",seven_step3="bf826b",
              seven_seat="9b6a42",seven_vinyl="977c67",seven_edge="947b66")

COLORS.update(canvas0="428c83",canvas1="61a498",canvas2="79b2ab",canvas3="92c6b9")

COLORS.update(service_blue="7aa6bc",service_edge="628aa1")
COLORS.update(flame_seam="746b5b",flame_light="c9bfae",flame_bed="bfb49e",
              flame_warm="c2b196",flame_gray="bcb6a9")

COLORS.update(yun_pale="e8e0d2",yun_roof="b93d38",yun_rib="993635",
              yun_gable="c69679",yun_louvre="aaa69c",yun_sash="a9aba6",
              yun_well="746a63",yun_attic="4b4846",yun_small="554c46",
              yun_return="a44e3c",yun_cap="b8af9f",yun_edge="c5b6a0",
              yun_shade="76665b",yun_base="8c8177",yun_balcony="e3d5bc",
              yun_room="c6947a",yun_sand="d9b9a4",yun_rail="b8b9ab",
              yun_deep="414d47",yun_green="66857d",yun_blue="566e73",
              yun_cloud="879f99",yun_blind="a9b4a5",yun_frost="bac8bb",
              yun_detail="8c6953",yun_soffit="e2cfb5",yun_concrete="ac9f94",
              yun_silver="c5c3b9",yun_step="bfb09d",yun_glass="7b8881")

COLORS.update(coach_green="81c578",coach_ribbon="66ad6d",coach_ivory="d0cbb9",
              coach_crown="bddab2",coach_post="353739",coach_pane="374b4d",
              coach_wind="465554",coach_step="62635e",coach_gold="c3a045",
              coach_stop="b92d23",coach_light="eedfc1")

COLORS.update(yun_pool="2f5047")
COLORS.update(led_red="ff2c21",display_umber="493735",display_lip="755d4e",
              notice_yellow="ecc562",notice_blue="375079",notice_jade="297261",
              notice_light="b4d2dc",notice_white="f1e7ca")

COLORS.update(lawn_skirting="d1999a",lawn_plaster="dfded6",lawn_flat="535051",
              lawn_lip="777371",lawn_tan="ae8671",lawn_sand="c4b29b",
              lawn_gate="2e424a",lawn_tile="bf5b51",lawn_lap="a14c46",
              lawn_high="c26759",lawn_sky="93acc3",lawn_slat="a1b3ca",
              lawn_strip="8094af",lawn_canvas="427d83",lawn_path="bb906d",
              lawn_aluminium="a7aba7",lawn_coping="bfad98")

COLORS.update(rear_cream="e1ddd5",rear_skirting="ab7278",rear_ribbon="bb8188",
              rear_cap="b4767e",rear_mortar="935b60",rear_shade="845059",
              rear_concrete="b1aaa2",rear_tread="978f88",rear_shadow="625e5e",
              rear_stone="b5ad9e",rear_brow="d2cdbd",rear_damp="b5aea3",
              rear_rain="968f87",rear_spot="817974",rear_rust="815449",
              rear_teal="245478",rear_paint="346486",rear_jamb="27485c",
              rear_wire="5a5955",rear_pane="333845",rear_vent="626675",
              rear_handle="453136",rear_mesh="3c4347",rear_haze="849199",
              rear_sash="bcbab6",rear_bead="4a5456",rear_sill="e0daca",
              rear_hollow="464240",rear_ochre="ac864e",rear_trail="c2b8a5")

for i,col in enumerate(("d5d1c6","cfcabf","c7c3b9","bfbbb2","b5b2aa",
                        "aba8a1","a19e98","949390","83817f")):
    COLORS["rear_tint"+str(i)]=col

COLORS.update(hill_grout="b4ac97",hill_grit="9c9788",hill_bed="c6bba2",
              hill_stone="756d5d",hill_dust="88816f",hill_rim="afa999",
              hill_sand="9d9284",hill_bank="8e8674",hill_ochre="ab8a63",
              hill_soil0="846b47",hill_soil1="77613e",hill_soil2="715d3e")
for i,col in enumerate(("504c48","696967","817c72","969287","595552",
                        "686359","6f6c63","79736a","918777","b2a58e")):
    COLORS["hill_chip"+str(i)]=col

COLORS.update(culm_ash="8d9577",culm_winter="abac92",bud_deep="cb526b",
              bud_sun="f9b0b5",bud_warm="e68b99",bud_core="ffe3a2")
COLORS.update(sun_bin="e5b829",bin_lid="f4d344",hydrant_red="99213a",hydrant_ruby="722338",
              hydrant_rose="ae3049",nickel_band="c7c887")
COLORS.update(hill_mulch0="745c43",hill_mulch1="806c4d",hill_mulch2="89724e",
              hill_moss0="75703f",hill_moss1="7f8047",hill_moss2="86874d",
              litter0="6d4b2f",litter1="815838",litter2="9e7b4f",litter3="b29368",litter4="c69b62")
COLORS.update(load_coral="ce5b42",load_red="b44c3b",load_sash="546377",
              load_frost="95b0c1",load_glass="688393",load_cool="d8d5ca",
              load_strip="cbc9c0",load_shade="535556",load_rose="d6879a")
COLORS.update(hall_frame="87898b",hall_lead="605b59",hall_bronze="4f4948",
              hall_snow="babbb7",hall_lime="b6b9b7",hall_shadow="625e5a",
              hall_roll0="a89f92",hall_roll1="a59c92",hall_roll2="a89e94",
              hall_roll3="a09a92",hall_roll4="a6a099")
COLORS.update(star_seat="afa69d",star_rim="d6cfc5",star_lip="e6dfd1",star_tile0="c9bfb4",
              star_tile1="ccc2b7",star_tile2="c7bdb2",star_tile3="cbbeb1")
COLORS.update(verge_east="a69a8e",verge_west="b1a699",verge_joint="766c61",
              verge_slab0="c5bbb0",verge_slab1="b8afa3")
COLORS.update(verge_brick0="968c80",verge_brick1="9d9385",verge_brick2="9a8f81",
              verge_brick3="a39785",verge_brick4="8c8377",verge_band="bcb9ac")
for j,swatch in enumerate(("382e2c","4b3530","603f35","76473d","985047")):
    COLORS[f"leafplum_{j}"]=swatch
COLORS.update(quad_ash="bbbbbc",quad_grout="959596",quad_dark="494c50",
              quad_mullion="575e64",quad_hinge="646b71",quad_tin="a9adb0",
              quad_copper="995034",quad_glass="536871",quad_blind="8f9ea2",
              quad_inner="343e42",quad_back="272e35",quad_pane0="4e626a",
              quad_pane1="627680",quad_pane2="526676",quad_pane3="6b797a",
              quad_pane4="3f505d",quad_pane5="769297",quad_pane6="8babad",
              quad_floor0="a99d8d",quad_floor1="b3a698",quad_floor2="a89d8d",
              quad_trim="c4c7c5",quad_dry="8c8075",quad_stain="827770")
for j,swatch in enumerate(("bebfbf","c1c1bf","babab9","bcbdbd","b9bcbe","c0c0c1")):
    COLORS[f"quad_face{j}"]=swatch
COLORS.update(bays_slab="ada79b",bays_field="aea599",bays_joint="706658",
              bays_plain="b3a99b",bays_cloud="a79d90",bays_inset="938e85",
              bays_iron="665346",bays_kerb="aba394",bays_grey="bab5a9",
              bays_repair="99948d",bays_dry="bdb09e",bays_red="824946")
COLORS.update(post_skin="d9dbd2",post_blue="29638a",post_rose="cb7a72",post_soil="a08a64")
MAT = {k:i for i,k in enumerate(COLORS)}
MATERIALS = [{"name":k,"srgb":col,"style":style(k)} for k,col in COLORS.items()]
