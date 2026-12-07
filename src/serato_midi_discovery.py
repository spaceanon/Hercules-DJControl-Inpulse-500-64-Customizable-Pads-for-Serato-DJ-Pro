"""Build the read-only research catalog. This module is not part of the application."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from prepared_functions import FX_SELECTION_RECIPES
from prepared_preset import existing_export, snapshot_differences
from profiles import ABSOLUTE_7_DEFAULTS, autosave_preset, data_dir, load_profiles, read_preset_xml, input_signature


ROOT = Path(__file__).resolve().parent
ARCHIVES = "https://codeload.github.com"
REPOS = {
    "guillain/DJ-MIDI-Studio": ("GPL-3.0 repository", "data/", "1e2659eb33d9ae4780e03088814546191038258d"),
    "rarous/serato-playground": ("CC BY-SA 4.0 repository", "XONE", "bf61301dbd3bb8b399f5edbd3695a1f17dd67963"),
    "marscanbueno/serato-dj-pro-midi-maps": ("MIT repository", "marS_", "b6d1bfb767b063416de7390f853b170b2dbd5e70"),
    "MutterOberin/SDJ-MidiMappings": ("See original repository terms", "Seventy-Two", "0339b9a2d23ff72860a35f3c580a6c0b79cddd3a"),
}
GISTS = {
    "6e70dcfb7242199d99e59eadf076a375": "Ableton Push Mk1",
    "f04130a0a38a85371815051b25f72009": "Pioneer DJM-S3",
    "7be3d51931b6fe65b6909bd8211878a3": "Behringer CMD DC-1",
    "7961220a41ccb37dea914fe4f7653c65": "Xone K2 Cue",
    "2fbeea02d3937cbb631a": "Novation Launchpad",
    "8aac287cfd2ec60cc5ba": "Novation Launch Control",
    "653ae042cc983bcdfbf5": "Launchpad loop controls",
}
ARTICLES = {
    "DJ TechTools jogwheels and modifiers": "https://djtechtools.com/2018/04/11/hacking-serato-djs-midi-mapping-jogwheels-touchstrips-and-modifiers/",
    "DJ TechTools tone play and cue deletion": "https://djtechtools.com/2018/10/29/even-more-serato-dj-pro-midi-hacking-deleting-cue-points-tone-play-multiple-modifiers/",
}
REDDIT = "https://www.reddit.com/r/DJs/comments/w8a63c/here_is_a_serato_dj_pro_midi_dump_for_all_of_you/"
CLASSIFICATIONS = ("Already Implemented", "New Candidate", "Imported", "Hardware Verified", "Requires MIDI Learn",
                   "Experimental", "Hardware Dependent", "License Dependent", "Output Only", "Unsupported")
HARDWARE_REFS = {
    "platter_move": "https://support.serato.com/hc/en-us/articles/225065788-MIDI-Platters",
    "platter_touch": "https://support.serato.com/hc/en-us/articles/225065788-MIDI-Platters",
    "audio_deck_setup_phono": "https://github.com/marscanbueno/serato-dj-pro-midi-maps/blob/master/PioneerDJM-S9.md",
    "channel_effects_select": "https://support.serato.com/hc/en-us/articles/10218214049679-Channel-FX-compatible-hardware",
}
FLIP_REF = "https://support.serato.com/hc/en-us/articles/203157550-Serato-Flip-User-Guide"
KEY_REF = "https://support.serato.com/hc/en-us/articles/207748178-Key-Shift-and-Key-Sync-with-Pitch-n-Time-DJ"


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def read_url(url, limit=6 * 1024 * 1024):
    request = Request(url, headers={"User-Agent": "Inpulse-Extended-discovery"})
    with urlopen(request, timeout=16) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"Reference exceeds its read limit: {url}")
    return data


def xml_root(payload):
    if b"<!doctype" in payload.replace(b"\0", b"").lower():
        raise ValueError("DOCTYPE is outside the mapping corpus")
    return ET.fromstring(payload)


def source(title, kind, url=None, **fields):
    return {"title": title, "kind": kind, **({"url": url} if url else {}), **fields}


def repository_maps(item):
    repo, (terms, prefix, revision) = item
    result = []
    payload = read_url(f"{ARCHIVES}/{repo}/zip/{revision}", limit=100 * 1024 * 1024)
    with ZipFile(BytesIO(payload)) as archive:
        for member in archive.infolist():
            path = member.filename.partition("/")[2]
            if not path.startswith(prefix) or not path.endswith((".xml", ".xml.zip")):
                continue
            if member.file_size > 4 * 1024 * 1024:
                raise ValueError(f"Mapping too large to inspect: {path}")
            url = f"https://github.com/{repo}/blob/{revision}/{quote(path)}"
            info = source(f"{repo} / {path}", "public_mapping", url, terms=terms, revision=revision)
            data = archive.read(member)
            if path.endswith(".zip"):
                with ZipFile(BytesIO(data)) as inner:
                    result.extend((dict(info, archive_member=entry.filename), inner.read(entry)) for entry in inner.infolist()
                                  if entry.filename.endswith(".xml") and entry.file_size < 4 * 1024 * 1024)
            else:
                result.append((info, data))
    return result


def gist_maps(item):
    gist_id, title = item
    payload = read_url(f"{ARCHIVES}/gist/{gist_id}/zip/HEAD")
    with ZipFile(BytesIO(payload)) as archive:
        return [(source(f"{title} / {Path(entry.filename).name}", "public_mapping", f"https://gist.github.com/{gist_id}",
                        terms="No reuse license assumed", revision=archive.comment.decode("ascii") or None), archive.read(entry))
                for entry in archive.infolist() if entry.filename.endswith(".xml") and entry.file_size < 4 * 1024 * 1024]


class ArticleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def article_examples(item):
    title, url = item
    page = ArticleText()
    page.feed(read_url(url).decode("utf-8"))
    body = "\n".join(page.parts).translate(str.maketrans({"“": '"', "”": '"', "’": "'", "\xa0": " "}))
    root = ET.Element("midi")
    invalid = 0
    for match in re.finditer(r"<control\b[^>]*>.*?</control>", body, re.DOTALL):
        try:
            node = ET.fromstring(match.group())
        except ET.ParseError:
            invalid += 1
        else:
            root.append(node)
    return source(title, "public_inline", url, unparsed_control_fragments=invalid), root


def reddit_examples():
    # Manually transcribed facts from the post and the original author's comments.
    info = source("Reddit w8a63c / authored XML examples", "public_inline", REDDIT, controls=None,
                  note="Source uses placeholders. Deck IDs follow XML, independent of the Left/Right headings.")
    for tag in ("upfader", "deck_eq_lo", "deck_eq_mid", "deck_eq_hi", "touch_seek", "zoom_level_adjust"):
        for deck in ((0,) if tag == "zoom_level_adjust" else (0, 1)):
            data_type = "Relative 2's Complement" if tag == "zoom_level_adjust" else None
            data = {"control_type": "CC"} if tag == "touch_seek" else {}
            yield info, tag, {"direction": "input", "interaction": "click", "midi_event_type": "Control Change",
                              "midi_data_type": data_type, "message_options": data, "deck_set": "Default",
                              "deck_id": deck, "slot_id": 0, "parameters": {}, "conditions": [],
                              "translations": [{"attributes": {"action_on": "any", "behaviour": "explicit"}}]}
    for reversed_input, has_range in ((False, True), (False, False), (True, True)):
        translation = {"attributes": {}}
        if has_range:
            translation["ranges"] = [{"in_min": "-4", "in_max": "0", "out_min": "0", "out_max": "-4"}]
        yield info, "zoom_level_adjust", {"direction": "input", "interaction": "click", "midi_event_type": "Control Change",
                                          "midi_data_type": None, "message_options": {"reversed": "true"} if reversed_input else {},
                                          "deck_set": "Default", "deck_id": 0, "slot_id": 0, "parameters": {},
                                          "conditions": [], "translations": [translation]}


def supplemental_examples():
    def example(tag, interaction, message, arguments, *, deck=0, slot=0, scope="Default", **translation_details):
        return tag, {"direction": "input" if interaction == "click" else "output", "interaction": interaction,
                     "midi_event_type": message, "midi_data_type": None, "message_options": {}, "deck_set": scope,
                     "deck_id": deck, "slot_id": slot, "parameters": {}, "conditions": [],
                     "translations": [{"attributes": arguments, **translation_details}]}

    yield (source("Reddit / stem gain fragment", "public_inline",
                  "https://www.reddit.com/r/Serato/comments/19c3hr3/question_midi_mapping_for_stems_volume_control/"),
           *example("codfather_gain", "click", "Control Change", {"action_on": "any", "behaviour": "explicit"}))
    yield (source("Reddit / Slip on track load", "public_inline",
                  "https://www.reddit.com/r/DJs/comments/yytvcs/any_way_to_set_it_so_that_slip_is_on_by_default/",
                  note="Proposed combined click with load_track. Standalone response not established."),
           *example("slip_mode", "click", "Control Change", {"action_on": "any", "behaviour": "static", "static_value": "on"}))
    yield (source("Reddit / record gain range", "public_inline",
                  "https://www.reddit.com/r/Serato/comments/1gx4y5j/midi_mapping_how_to_set_consistent_record_gain/"),
           *example("record_gain", "click", "Note On", {},
                    ranges=[{"in_min": "0", "in_max": "1", "out_min": "0.7", "out_max": "0.7"}]))
    yield (source("Reddit / deck mute capture", "public_inline",
                  "https://www.reddit.com/r/Beatmatch/comments/1itqk65/trying_to_reverse_engineer_serato_midi_xml_files/",
                  app="3.1.4.890"),
           *example("mute", "click", "Control Change", {"action_on": "press", "behaviour": "toggle"}))
    info = source("Serato forum / Saved Loop and output example", "public_inline",
                  "https://serato.com/forum/discussion/1066513", note="The Saved Loop excerpt omits the enclosing MIDI control header.")
    yield info, *example("slot_reloop", "click", None, {"action_on": "press", "behaviour": "explicit"})
    yield info, *example("slot_reloop", "output", None, {"action_on": "any"},
                         aliases=[{"name": "off", "value": "25"}, {"name": "on", "value": "127"}])
    info = source("Reddit / effect dropdown feedback fragment", "public_inline",
                  "https://www.reddit.com/r/Serato/comments/1ww2ka2/midi_function_help/",
                  note="Author reports the illustrated output and condition did not behave as intended. No input definition is shown.")
    yield info, *example("effect_select", "output", None, {"action_on": "any"}, slot=1, scope="DJ Effects",
                        aliases=[{"name": "Pitch Looper", "value": "9"}, {"name": "Time Freeze", "value": "0"}])


def element_summary(node):
    result = {"tag": node.tag, "attributes": node.attrib}
    if node.text and node.text.strip():
        result["text"] = node.text.strip()
    if len(node):
        result["children"] = [element_summary(child) for child in node]
    return result


def translation(node):
    result = {"attributes": node.attrib}
    ranges = [item.attrib for item in node.findall("range")]
    if ranges:
        result["ranges"] = ranges
    aliases = [item.attrib for item in node.findall("alias")]
    if len(aliases) > 16:
        result["alias_summary"] = {"entry_count": len(aliases), "observed_values": sorted({a.get("value", "") for a in aliases}),
                                   "fingerprint": sha256(canonical(aliases).encode()).hexdigest()}
    elif aliases:
        result["aliases"] = sorted(aliases, key=canonical) if len({a.get("name") for a in aliases}) == len(aliases) else aliases
    other = [element_summary(child) for child in node if child.tag not in {"range", "alias"}]
    if other:
        result["other_parameters"] = other
    return result


def numeric(value):
    return int(value) if value is not None and re.fullmatch(r"-?\d+", value) else value


def xml_rows(control):
    data_type = control.get("data_type")
    midi_event = control.get("event_type")
    options = {name: value for name, value in control.attrib.items()
               if name not in {"channel", "control", "event_type", "data_type"}}

    def visit(parent, conditions):
        preceding = []
        for node in parent:
            if node.tag == "case":
                tests = [element_summary(test) for test in node.findall("condition")]
                yield from visit(node, [*conditions, {"case_parameters": node.attrib, "tests": tests,
                                                       "preceding_case_tests": preceding.copy()}])
                preceding.append(tests)
            elif node.tag == "userio":
                interaction = node.get("event")
                direction = "input" if interaction == "click" else "output" if interaction == "output" else "unknown"
                for fn in node:
                    if not isinstance(fn.tag, str):
                        continue
                    normalized = data_type
                    if direction == "input" and midi_event == "Control Change" and fn.tag in ABSOLUTE_7_DEFAULTS:
                        if data_type in (None, "Absolute 7"):
                            normalized = "Absolute 7"
                    params = {name: value for name, value in fn.attrib.items() if name not in {"deck_set", "deck_id", "slot_id"}}
                    other = [element_summary(child) for child in fn if child.tag != "translation"]
                    yield fn.tag, {"direction": direction, "interaction": interaction, "midi_event_type": midi_event,
                                   "midi_data_type": normalized, "message_options": options, "deck_set": fn.get("deck_set"),
                                   "deck_id": numeric(fn.get("deck_id")), "slot_id": numeric(fn.get("slot_id")),
                                   "parameters": params, "conditions": conditions,
                                   "translations": [translation(t) for t in fn.findall("translation")],
                                   **({"other_parameters": other} if other else {})}, data_type

    return visit(control, [])


def category_for(tag):
    for pattern, category in (
        (r"^(?:cue_point|cue_loop|hotcue)", "Hot Cues and Cue Loops"),
        (r"(?:flip|^multi_tab)", "Serato Flip and Panel Controls"),
        (r"beat_jump", "Beat Jump"), (r"(?:^|_)roll(?:_|$)", "Loop Roll"),
        (r"loop", "Loops"), (r"(?:stems|^codfather)", "Stems"),
        (r"^channel_effect", "Channel FX"), (r"^effect_", "Effects"),
        (r"^(?:sample_|sp6_)", "Sampler"),
        (r"(?:modifier|shift_state)", "Modifiers"), (r"(?:beatgrid|beat_grid|^grid_)", "Beatgrid"),
        (r"(?:fader|crossfade|gain|^deck_eq|^mute$|filter|master|headphone|^cue_mix)", "Mixer"),
        (r"(?:key|pitch_shift)", "Key and Key Sync"), (r"(?:pitch|tempo|^sync)", "Pitch and Tempo"),
        (r"(?:preview|library|crate|prepare|browse|search)", "Library"),
        (r"(?:platter|seek|waveform|zoom|scrub|beat_match)", "Waveform and Track Navigation"),
        (r"(?:load|instant_double|next_track|previous_track)", "Track Loading"),
        (r"(?:^play|stop|eject|censor|reverse|slip|quantiz|^cue$)", "Playback"),
    ):
        if re.search(pattern, tag):
            return category
    return "Other Controls"


def local_sources():
    auto = autosave_preset()
    active, profiles = load_profiles(data_dir() / "profiles.json")
    profile = profiles[active]
    manifest = Path(profile.prepared_manifest)
    baseline = existing_export(manifest.with_suffix(".xml"))
    local = [("Active profile's validated named export", "baseline", baseline.preset),
             ("Serato AUTO_SAVE.xml", "live_snapshot", auto)]
    local.extend(("Serato named preset / " + path.name, "named_preset", path)
                 for path in sorted(auto.parent.glob("*.xml")) if path != auto)
    local.extend(("Project export / " + path.name, "project_experiment", path)
                 for path in sorted((ROOT / "MIDI Exports").rglob("*.xml")) if not path.name.startswith("Inpulse Original "))
    local.extend(("Archived source / " + path.name, "local_archive", path)
                 for path in sorted((ROOT / "MIDI Exports").glob("Inpulse Original *.xml")))
    local.extend(("Project probe / " + path.name, "project_experiment", path)
                 for path in (ROOT / "SERATO_PLAY_PROBE.xml", ROOT / "SERATO_BEAT_JUMP_PROBE.xml") if path.exists())
    inputs = Counter(state for state, _ in snapshot_differences(auto, baseline).values())
    summary = {"user_reported_assignments": 230, "validated_profile_manifest_assignments": baseline.count,
               "built_in_recipe_assignments": len(FX_SELECTION_RECIPES), "active_snapshot_readback": dict(inputs),
               "self_marked_verifications_in_active_profile": len(profile.prepared_verified),
               "active_profile_saved_routes": len(profile.routes), "active_profile_saved_calibrations": len(profile.fx_selections)}
    return summary, local


def live_evidence(tag, definition, imported):
    if (not imported or definition["conditions"] or definition["message_options"] or definition["parameters"]
            or definition["deck_id"] not in (0, 1) or len(definition["translations"]) != 1):
        return []
    mode, slot = definition["midi_data_type"], definition["slot_id"]
    exact = definition["translations"][0]
    if (tag == "effect_scroll" and mode == "Relative 2's Complement" and slot in (0, 1)
            and definition["deck_set"] == "DJ Effects" and definition["midi_event_type"] == "Control Change"
            and exact == {"attributes": {"action_on": "any", "behaviour": "explicit"}}):
        confirmed = slot == 1
        return [{"outcome": "confirmed" if confirmed else "no_response", "cc_values": [1, 127],
                 "result": "Next and Previous in the first visible slot" if confirmed else "No relative response",
                 "source": "SERATO_FX_SLOT_INVESTIGATION.md", "build": "5.0.0.1278"}]
    if definition["deck_set"] != "Default" or definition["midi_event_type"] != "Note On":
        return []
    size = tag == "beat_jump_step" and slot in range(5, 11) and exact == {"attributes": {"action_on": "press", "behaviour": "explicit"}}
    jump = tag == "beat_jump" and slot == 0 and exact in (
        {"attributes": {"action_on": "press", "behaviour": "static", "static_value": value}} for value in ("forward", "backward")
    )
    if size or jump:
        return [{"outcome": "confirmed", "result": "User-tested manual MIDI Learn shape on both decks. Prepared-address behavior was not retested here.",
                 "source": "SERATO_FUNCTION_RESEARCH.md#v123-controlled-investigation", "build": "5.0.0.1278"}]
    return []


def finalize_variant(tag, definition, evidence, sources):
    kinds = {sources[key]["kind"] for key in evidence}
    direction = definition["direction"]
    implemented = direction == "input" and "baseline" in kinds
    imported = direction == "input" and "live_snapshot" in kinds
    actions = live_evidence(tag, definition, imported)
    verified = any(item["outcome"] == "confirmed" for item in actions)
    flags = {"Already Implemented"} if implemented else {"New Candidate"} if direction == "input" else set()
    dependencies = {}
    if imported:
        flags.add("Imported")
    if verified:
        flags.add("Hardware Verified")
    if direction == "output":
        flags.add("Output Only")
    if direction == "input" and (not imported or tag in {"effect_scroll", "effect_bank_beats_multiplier"}) and not verified:
        flags.add("Experimental")
    if tag in HARDWARE_REFS:
        flags.add("Hardware Dependent")
        dependencies["hardware"] = HARDWARE_REFS[tag]
    if tag.startswith("flip_") or tag == "absolute_key_shift":
        flags.add("License Dependent")
        dependencies["license"] = FLIP_REF if tag.startswith("flip_") else KEY_REF
    if direction == "output":
        next_evidence = "Feedback test only"
    elif direction != "input":
        next_evidence = "Identify interaction"
    elif verified:
        next_evidence = "Exact tested scope documented"
    elif imported:
        next_evidence = "Hardware test"
    else:
        next_evidence = "Reference-build capture or controlled roundtrip, then hardware test"
    source_rows = [{"id": key, "observed_midi_data_types": sorted(record["types"], key=str),
                    **({"shares_control_with_input_tags": sorted(record["peers"])} if record["peers"] else {})}
                   for key, record in sorted(evidence.items())]
    return {"id": sha256(canonical((tag, definition)).encode()).hexdigest()[:20],
            "definition": definition, "sources": source_rows,
            "classifications": [label for label in CLASSIFICATIONS if label in flags], "next_evidence": next_evidence,
            **({"practical_evidence": actions} if actions else {}), **({"dependency_sources": dependencies} if dependencies else {})}


def coordinates(definition):
    return definition["deck_set"], definition["deck_id"], definition["slot_id"]


def condition_index(families):
    result = defaultdict(dict)

    def collect(family, node, source_ids):
        if {"operator", "cmp_value"} & node["attributes"].keys():
            entry = result[node["tag"]].setdefault(canonical(node), (node, set(), set()))
            entry[1].update(source_ids)
            entry[2].add(family)
        for child in node.get("children", []):
            collect(family, child, source_ids)

    for family in families:
        for variant in family["variants"]:
            source_ids = [record["id"] for record in variant["sources"]]
            for case in variant["definition"]["conditions"]:
                for condition in case["tests"]:
                    collect(family["id"], condition, source_ids)
    return [{"id": tag, "role": "case predicate", "also_has_input_or_output": any(f["id"] == tag for f in families),
             "examples": [{"predicate": node, "source_ids": sorted(ids), "used_by": sorted(tags)}
                          for _, (node, ids, tags) in sorted(definitions.items())]}
            for tag, definitions in sorted(result.items())]


def assemble_catalog():
    profile_file = data_dir() / "profiles.json"
    profile_digest = sha256(profile_file.read_bytes()).digest()
    baseline, local = local_sources()
    prior = json.loads((ROOT / "SERATO_FUNCTION_CATALOG.json").read_bytes())["entries"]
    previous_names = {item["id"]: item for item in prior if item["id"]}
    source_index, variants = {}, defaultdict(dict)
    experimental_tags = {recipe.identifier for recipe in FX_SELECTION_RECIPES.values() if recipe.experimental}
    problems = []
    local_digests = {}

    def index_source(info):
        key = sha256(info["title"].encode()).hexdigest()[:12]
        source_index[key] = info
        return key

    def add(key, tag, definition, original_type, peers=()):
        entry = variants[tag].setdefault(canonical(definition), (definition, {}))
        observed = entry[1].setdefault(key, {"types": set(), "peers": set()})
        observed["types"].add(original_type)
        observed["peers"].update(peer for peer in peers if peer != tag)

    def inspect(info, root, controls=None):
        if root.tag != "midi":
            raise ValueError(f"Unexpected XML root {root.tag!r}")
        controls = list(root.iter("control")) if controls is None else controls
        grouped = [list(xml_rows(control)) for control in controls]
        rows = [row for group in grouped for row in group]
        info.update(app=(root.get("app") or "").strip() or None, controls=len(controls),
                    function_occurrences=len(rows), unmapped_control_elements=sum(not group for group in grouped),
                    controls_with_multiple_input_definitions=sum(sum(row[1]["direction"] == "input" for row in group) > 1 for group in grouped))
        key = index_source(info)
        for group in grouped:
            peers = {tag for tag, definition, _ in group if definition["direction"] == "input"}
            for tag, definition, data_type in group:
                add(key, tag, definition, data_type, peers if definition["direction"] == "input" else ())

    for title, kind, path in local:
        payload, root, controls = read_preset_xml(path)
        digest = sha256(payload).hexdigest()
        local_digests[path] = digest
        inspect(source(title, kind, sha256=digest), root, controls)
        if kind == "live_snapshot":
            baseline["current_autosave_control_elements"] = len(controls)
            baseline["current_autosave_distinct_input_controls"] = len({canonical(input_signature(c)) for c in controls
                                                                      if input_signature(c)[3]})

    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = {title: pool.submit(gist_maps, (key, title)) for key, title in GISTS.items()}
        jobs.update({repo: pool.submit(repository_maps, (repo, details)) for repo, details in REPOS.items()})
        article_jobs = {title: pool.submit(article_examples, (title, url)) for title, url in ARTICLES.items()}
        for title, job in jobs.items():
            try:
                results = job.result()
                if not results:
                    raise ValueError("No accessible mapping XML in source")
                for info, payload in results:
                    inspect(dict(info, sha256=sha256(payload).hexdigest()), xml_root(payload))
            except (OSError, KeyError, ValueError, ET.ParseError) as error:
                problems.append({"source": title, "reason": str(error)})
        for title, job in article_jobs.items():
            try:
                info, root = job.result()
                inspect(info, root)
            except (OSError, ValueError) as error:
                problems.append({"source": title, "reason": str(error)})
    for examples in (reddit_examples(), supplemental_examples()):
        for info, tag, definition in examples:
            add(index_source(info), tag, definition, definition["midi_data_type"])

    families = []
    for tag, records in sorted(variants.items()):
        display = previous_names.get(tag, {})
        definitions = [finalize_variant(tag, definition, evidence, source_index)
                       for definition, evidence in (records[key] for key in sorted(records))]
        input_defs = [item for item in definitions if item["definition"]["direction"] == "input"]
        if tag in experimental_tags:
            for item in input_defs:
                labels = item["classifications"]
                if "Already Implemented" in labels and "Hardware Verified" not in labels and "Experimental" not in labels:
                    labels.append("Experimental")
        base_defs = [item for item in input_defs if "Already Implemented" in item["classifications"]]
        new_coords = {coordinates(item["definition"]) for item in input_defs} - {coordinates(item["definition"]) for item in base_defs}
        flags = {label for item in definitions for label in item["classifications"]}
        if input_defs:
            flags.discard("Output Only")
        if base_defs:
            flags.discard("New Candidate")
        families.append({"id": tag, "name": display.get("name", tag.replace("_", " ").capitalize()),
                         "category": category_for(tag), "known_to_previous_catalog": tag in previous_names,
                         "classifications": [label for label in CLASSIFICATIONS if label in flags],
                         "new_coordinates_vs_profile": [dict(zip(("deck_set", "deck_id", "slot_id"), coord))
                                                        for coord in sorted(new_coords, key=canonical)],
                         "variants": definitions})

    ui = json.loads((ROOT / "SERATO_MIDI_DISCOVERY_UI.json").read_bytes())
    predicates = condition_index(families)
    reference_only = [{"id": item["id"], "name": item["name"], "category": item["category"],
                       "classifications": ["Output Only"] if item["direction"] == "output" else ["Requires MIDI Learn"],
                       "evidence": item["description"], "sources": item.get("sources", [])}
                      for item in prior if item["id"] and item["id"] not in variants]
    counts = Counter()
    for family in families:
        flags = family["classifications"]
        counts["families_with_baseline_input"] += "Already Implemented" in flags
        counts["candidate_input_families_absent_from_baseline"] += "New Candidate" in flags
        counts["input_families_new_to_previous_project_catalog"] += (not family["known_to_previous_catalog"] and
                                                                    any(v["definition"]["direction"] == "input" for v in family["variants"]))
        counts["output_only_families"] += "Output Only" in flags
        counts["additional_deck_slot_coordinates_on_baseline_families"] += len(family["new_coordinates_vs_profile"]) if "Already Implemented" in flags else 0
        counts["observed_coordinates_of_candidate_input_families"] += len(family["new_coordinates_vs_profile"]) if "New Candidate" in flags else 0
    all_variants = [item for family in families for item in family["variants"]]
    counts.update({"families_with_parsed_xml_or_original_fragments": len(families), "definition_variants": len(all_variants),
                   "baseline_input_variants": sum("Already Implemented" in v["classifications"] for v in all_variants),
                   "candidate_input_variants": sum("New Candidate" in v["classifications"] for v in all_variants),
                   "imported_input_variants": sum("Imported" in v["classifications"] for v in all_variants),
                   "hardware_verified_variants_in_documented_scope": sum("Hardware Verified" in v["classifications"] for v in all_variants),
                   "input_variants_pending_hardware_test": sum(v["definition"]["direction"] == "input" and "Hardware Verified" not in v["classifications"] for v in all_variants),
                   "documented_ui_targets_and_limits": len(ui),
                   "documented_ui_targets_requiring_midi_learn": sum("Requires MIDI Learn" in e["classifications"] for e in ui),
                   "older_catalog_references_without_parsed_variant": len(reference_only),
                   "case_predicate_tags": len(predicates),
                   "public_mapping_or_fragment_sources": sum(s["kind"].startswith("public_") for s in source_index.values())})
    if (sha256(profile_file.read_bytes()).digest() != profile_digest
            or any(sha256(path.read_bytes()).hexdigest() != digest for path, digest in local_digests.items())):
        raise ValueError("A source MIDI snapshot changed during discovery. Rerun against the new snapshot.")
    return {"schema": 1, "reference_build": "5.0.0.1278", "baseline": baseline, "counts": dict(counts),
            "classification_vocabulary": CLASSIFICATIONS, "sources": source_index, "source_failures": problems,
            "families": families, "case_predicates": predicates, "documented_ui": ui, "reference_only": reference_only}


if __name__ == "__main__":
    catalog = assemble_catalog()
    print(json.dumps({"baseline": catalog["baseline"], "counts": catalog["counts"],
                      "source_failures": catalog["source_failures"]}, indent=2))
    if catalog["source_failures"]:
        raise SystemExit("Source acquisition was incomplete. The saved catalog was not replaced.")
    target = ROOT / "SERATO_MIDI_DISCOVERY_CATALOG.json"
    target.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
