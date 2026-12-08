import pytest
from pyschval.schematron.validate import apply_schematron_validation
from pyschval.types.result import SchematronResult

from ..conftest import SimpleTEIWriter, add_tei_namespace


@pytest.mark.parametrize(
    "constraints_fixture", ["main_constraints", "intro_constraints", "lit_constraints"]
)
@pytest.mark.parametrize("element", ["persName", "placeName", "orgName", "term"])
@pytest.mark.parametrize(
    "content, valid",
    [
        ("Foo Bar", True),
        ("<hi>Foo</hi> Bar", True),
        ("\n   <choice><abbr>Jo</abbr><expan>Johannes</expan></choice> Linck", True),
        (
            "\n   <choice>\n      <abbr>Albr</abbr>\n      <expan>Albrecht</expan>\n   </choice>\n",
            True,
        ),
        ("<hi>Foo</hi>\n   ", True),
        (
            "<choice> <sic>Sirilli</sic> <corr>\n"
            "  <app><lem>Cirilli</lem><rdg>Cyrilli</rdg></app>\n"
            "</corr> </choice>",
            True,
        ),
        ("<choice> <sic> Sirilli</sic><corr>Cirilli</corr> </choice>", False),
        ("<choice> <sic>Sirilli</sic><corr>Cirilli</corr> </choice> ", False),
        ("<app> <lem>Cirilli</lem> <rdg>Cyrilli</rdg> </app>", True),
        ("<app> <lem>Cirilli</lem> <rdg>Cyrilli </rdg> </app>", False),
        (" <hi>Foo</hi>", False),
        ("<hi>Foo</hi> ", False),
        (" Foo", False),
        ("Foo ", False),
        ("&#9;Foo", False),
        ("Foo&#10;", False),
        ("<hi> Foo</hi>", False),
        ("<hi>Foo </hi>", False),
    ],
)
def test_entity_boundary_whitespace(
    request: pytest.FixtureRequest,
    writer: SimpleTEIWriter,
    constraints_fixture: str,
    element: str,
    content: str,
    valid: bool,
):
    constraints = request.getfixturevalue(constraints_fixture)
    attribute = " type='unknown'" if element == "term" else ""
    markup = f"<p><{element}{attribute}>{content}</{element}>vgl. (†1712)</p>"
    writer.write("entity", add_tei_namespace(markup))
    reports = apply_schematron_validation(input=writer.list(), isosch=constraints)
    assert reports[0].report.is_valid() is valid


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "invalid-element-with-calendar-but-no-other-dating-attributes",
            "<date calendar='gregorian'>Foo</date>",
            False,
        ),
        (
            "valid-element-with-calendar-and-another-dating-attributes",
            "<date calendar='gregorian' when-custom='1000-01-01'>Foo</date>",
            True,
        ),
        (
            "valid-element-with-calendar-and-two-other-dating-attributes",
            "<date calendar='gregorian' from-custom='1000-01-01' to-custom='1001-01-00'>Foo</date>",
            True,
        ),
        (
            "valid-time-without-calendar",
            "<time when-custom='08:48:00'><del>foo</del> bar</time>",
            True,
        ),
    ],
)
def test_constraint_sch_att_calendar(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the usage of other attributes in combination with @calendar."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-datable-with-when",
            "<date calendar='gregorian' when-custom='2020-01-01'>Foo</date>",
            True,
        ),
        (
            "invalid-datable-with-when-and-from",
            """<date calendar='gregorian'
                     when-custom='2020-01-01'
                     from-custom='2020-12-31'>Foo</date>""",
            False,
        ),
        (
            "invalid-datable-with-when-and-to",
            """<date calendar='gregorian'
                     when-custom='2020-01-01'
                     to-custom='2020-12-31'>Foo</date>""",
            False,
        ),
        (
            "invalid-datable-with-when-and-notBefore",
            """<date calendar='gregorian'
                     when-custom='2020-01-01'
                     notBefore-custom='2020-12-31'>Foo</date>""",
            False,
        ),
        (
            "invalid-datable-with-when-and-notAfter",
            """<date calendar='gregorian'
                     when-custom='2020-01-01'
                     notAfter-custom='2020-12-31'>Foo</date>""",
            False,
        ),
        (
            "valid-datable-with-from-and-to",
            """<date calendar='gregorian'
                     from-custom='2020-01-01'
                     to-custom='2020-12-31'>Foo</date>""",
            True,
        ),
        (
            "invalid-datable-with-to-without-from",
            "<date calendar='gregorian' to-custom='2020-01-01'>Foo</date>",
            False,
        ),
        (
            "invalid-datable-with-from-without-to",
            "<date calendar='gregorian' from-custom='2020-01-01'>Foo</date>",
            False,
        ),
        (
            "invalid-datable-with-from-and-to-and-notBefore",
            """<date calendar='gregorian'
                     from-custom='2020-01-01' to-custom='2020-12-31'
                     notBefore-custom='2019'>Foo</date>""",
            False,
        ),
        (
            "invalid-datable-with-from-and-to-and-notAfter",
            """<date calendar='gregorian'
                     from-custom='2020-01-01' to-custom='2020-12-31'
                     notAfter-custom='2019'>Foo</date>""",
            False,
        ),
        (
            "invalid-datable-with-to-before-from",
            """<date calendar='gregorian'
                     from-custom='2000-01-01'
                     to-custom='1000-12-31'>Foo</date>""",
            False,
        ),
        (
            "invalid-datable-with-notAfter-before-notBefore",
            """<date calendar='gregorian'
                     notBefore-custom='2000-01-01'
                     notAfter-custom='1000-12-31'>Foo</date>""",
            False,
        ),
    ],
)
def test_constraint_sch_att_data_custom(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Tests the various constraints defined by sch-data-custom."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-unit-and-quantity-with-value-unknown",
            "<damage agent='clipping' unit='unknown' quantity='unknown'>Foo</damage>",
            True,
        ),
        (
            "invalid-unit-and-quantity-with-value-unknown",
            "<damage agent='clipping' unit='unknown' quantity='1'>Foo</damage>",
            False,
        ),
    ],
)
def test_constraint_sch_att_dimensions(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Tests the value "unknown" for @unit and @quantity."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-element-with-unit-and-quantity",
            "<damage agent='clipping' unit='cm' quantity='1'>Foo</damage>",
            True,
        ),
        (
            "invalid-element-with-unit-without-quantity",
            "<damage agent='clipping' unit='cm'>Foo</damage>",
            False,
        ),
        (
            "invalid-element-without-unit-with-quantity",
            "<damage agent='clipping' quantity='1'>Foo</damage>",
            False,
        ),
    ],
)
def test_constraint_sch_att_dimensions_2(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the dependency of @unit and @quantity."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-quantity-zero-currency",
            "<measure type='currency' unit='lb' quantity='0'>0 lb</measure>",
            True,
        ),
        (
            "valid-quantity-zero-currency-as-float",
            "<measure type='currency' unit='lb' quantity='0.0'>0 lb</measure>",
            True,
        ),
        (
            "valid-quantity-zero-volume",
            "<measure type='volume' unit='Vierling' quantity='0'>– flg</measure>",
            True,
        ),
        (
            "valid-quantity-zero-volume-as-float",
            "<measure type='volume' unit='Vierling' quantity='0.0'>– flg</measure>",
            True,
        ),
        (
            "invalid-quantity-zero-length",
            "<measure type='length' unit='cm' quantity='0'>0 cm</measure>",
            False,
        ),
        (
            "invalid-quantity-zero-length-as-float",
            "<measure type='length' unit='cm' quantity='0.0'>0 cm</measure>",
            False,
        ),
    ],
)
def test_constraint_att_dimensions_3(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the constraint for @quantity being 0."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-spanTo",
            "<p><delSpan spanTo='del1'/><anchor xml:id='del1'/></p>",
            True,
        ),
        (
            "invalid-spanTo",
            "<p><anchor xml:id='del1'/><delSpan spanTo='del1'/></p>",
            False,
        ),
    ],
)
def test_constraint_sch_att_span_to(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the global constraint for @spanTo."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-facs",
            "<body><pb facs='foo_1r'/></body>",
            True,
        ),
        (
            "invalid-facs-with-two-underscores",
            "<body><pb facs='foo__1r'/></body>",
            False,
        ),
    ],
)
def test_constraint_sch_att_facs(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the constraint for @facs."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-wit-referencing-a-witness-element",
            """
            <div>
                <witness xml:id="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d">
                    <msDesc>
                        <head>foo</head>
                        <physDesc>
                            <objectDesc>
                                <supportDesc>
                                    <support>
                                        <material type="paper"/>
                                    </support>
                                </supportDesc>
                            </objectDesc>
                            <bindingDesc>
                                <p>Foo</p>
                            </bindingDesc>
                        </physDesc>
                        <history>
                            <origin>
                                <origDate type="document" calendar="gregorian" when-custom="1600-01-01"/>
                            </origin>
                        </history>
                    </msDesc>
                </witness>
                <rdg wit="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d"/>
            </div>
            """,
            True,
        ),
        (
            "valid-wit-referencing-a-bibl-element",
            """
            <div>
                <listBibl>
                    <bibl xml:id="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d">Foo</bibl>
                </listBibl>
                <rdg wit="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d"/>
            </div>
            """,
            True,
        ),
        (
            "invalid-wit-referencing-a-wrong-element",
            """
            <div>
                <anchor xml:id="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d"/>
                <rdg wit="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d"/>
            </div>
            """,
            False,
        ),
        (
            "invalid-wit-missing-id",
            """
            <div>
                <rdg wit="id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d"/>
            </div>
            """,
            False,
        ),
    ],
)
def test_constraint_sch_att_wit(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the constraint for @wit."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-hand-referencing-a-handNote-element",
            """
            <div>
                <handNote xml:id="otherHand" />
                <handShift hand="otherHand"/>
            </div>
            """,
            True,
        ),
        (
            "invalid-hand-referencing-a-wrong-element",
            """
            <div>
                <anchor xml:id="otherHand" />
                <handShift hand="otherHand"/>
            </div>
            """,
            False,
        ),
        (
            "invalid-hand-referencing-no-xml-id",
            """
            <div>
                <handShift hand="otherHand"/>
            </div>
            """,
            False,
        ),
    ],
)
def test_constraint_sch_att_hand(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test the constraint for @hand."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-attribute-value-without-whitespace",
            "<supplied resp='MA'>foo</supplied>",
            True,
        ),
        (
            "valid_attribute-values-with-whitespace-in-between",
            "<supplied resp='MA CS'>foo</supplied>",
            True,
        ),
        (
            "invalid-attribute-value-starting-with-whitespace",
            "<supplied resp=' MA'>foo</supplied>",
            False,
        ),
        (
            "invalid-attribute-value-ending-with-whitespace",
            "<supplied resp='MA '>foo</supplied>",
            False,
        ),
    ],
)
def test_constraint_sch_trim_attributes(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test, if an attribute value starts or ends with whitespace."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-single-attribute-value",
            "<damage agent='clipping'><unclear>foo</unclear></damage>",
            True,
        ),
        (
            "valid-multiple-attribute-values",
            "<damage agent='clipping cancelled'><unclear>foo</unclear></damage>",
            True,
        ),
        (
            "invalid-duplicate-attribute-values",
            "<damage agent='clipping clipping'><unclear>foo</unclear></damage>",
            False,
        ),
        (
            "invalid-duplicate-attribute-values-in-random-order",
            "<damage agent='clipping cancelled clipping'><unclear>foo</unclear></damage>",
            False,
        ),
    ],
)
def test_constraint_sch_duplicate_attribute_values(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Test that no attribute has duplicate attribute values."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "invalid-empty-ab",
            "<ab type='address' place='cover'/>",
            False,
        ),
        (
            "invalid-empty-abbr",
            "<abbr/>",
            False,
        ),
        (
            "invalid-empty-add",
            "<add place='left_top'/>",
            False,
        ),
        (
            "invalid-empty-additional",
            "<additional/>",
            False,
        ),
        (
            "invalid-empty-author",
            "<author/>",
            False,
        ),
        (
            "invalid-empty-availability",
            "<availability/>",
            False,
        ),
        (
            "invalid-empty-bibl",
            "<bibl/>",
            False,
        ),
        (
            "invalid-empty-body",
            "<body/>",
            False,
        ),
        (
            "invalid-empty-custEvent",
            "<custEvent type='lost' notBefore-custom='1858-09-01' calendar='gregorian'/>",
            False,
        ),
        (
            "invalid-empty-custodialHist",
            "<custodialHist/>",
            False,
        ),
        (
            "invalid-empty-del",
            "<del/>",
            False,
        ),
        (
            "invalid-empty-dimensions",
            "<dimensions type='leaves'/>",
            False,
        ),
        (
            "invalid-empty-div",
            "<div/>",
            False,
        ),
        (
            "invalid-empty-docImprint",
            "<docImprint/>",
            False,
        ),
        (
            "invalid-empty-editorialDecl",
            "<editorialDecl/>",
            False,
        ),
        (
            "invalid-empty-encodingDesc",
            "<encodingDesc/>",
            False,
        ),
        (
            "invalid-empty-expan",
            "<expan/>",
            False,
        ),
        (
            "invalid-empty-extent",
            "<extent/>",
            False,
        ),
        (
            "invalid-empty-foreign",
            "<foreign xml:lang='la'/>",
            False,
        ),
        (
            "invalid-empty-fw",
            "<fw type='catchword'/>",
            False,
        ),
        (
            "invalid-empty-handDesc",
            "<handDesc/>",
            False,
        ),
        (
            "invalid-empty-head",
            "<head/>",
            False,
        ),
        (
            "invalid-empty-hi",
            "<hi rend='italic'/>",
            False,
        ),
        (
            "invalid-empty-history",
            "<history/>",
            False,
        ),
        (
            "invalid-empty-idno",
            "<idno xml:lang='de' source='http://foo.bar'/>",
            False,
        ),
        (
            "invalid-empty-item",
            "<item/>",
            False,
        ),
        (
            "invalid-empty-keywords",
            "<keywords/>",
            False,
        ),
        (
            "invalid-empty-label",
            "<label type='keyword' place='left_margin'/>",
            False,
        ),
        (
            "invalid-empty-lem",
            "<lem/>",
            False,
        ),
        (
            "invalid-empty-licence",
            "<licence target='https://creativecommons.org/licenses/by-nc-sa/4.0/'/>",
            False,
        ),
        (
            "invalid-empty-list",
            "<list/>",
            False,
        ),
        (
            "invalid-empty-listBibl",
            "<listBibl type='literature'/>",
            False,
        ),
        (
            "invalid-empty-listWit",
            "<listWit/>",
            False,
        ),
        (
            "invalid-empty-measure",
            "<measure type='age' unit='year' quantity='unknown'/>",
            False,
        ),
        (
            "invalid-empty-measureGrp",
            "<measureGrp/>",
            False,
        ),
        (
            "invalid-empty-msContents",
            "<msContents/>",
            False,
        ),
        (
            "invalid-empty-msItem",
            "<msItem/>",
            False,
        ),
        (
            "invalid-empty-note",
            "<note/>",
            False,
        ),
        (
            "invalid-empty-num",
            "<num value='1'/>",
            False,
        ),
        (
            "invalid-empty-objectDesc",
            "<objectDesc/>",
            False,
        ),
        (
            "invalid-empty-orgName",
            "<orgName ref='org000001'/>",
            False,
        ),
        (
            "invalid-empty-orig",
            "<orig/>",
            False,
        ),
        (
            "invalid-empty-origPlace",
            "<origPlace type='content' ref='loc123456'/>",
            False,
        ),
        (
            "invalid-empty-p",
            "<p/>",
            False,
        ),
        (
            "invalid-empty-persName",
            "<persName/>",
            False,
        ),
        (
            "invalid-empty-physDesc",
            "<physDesc/>",
            False,
        ),
        (
            "invalid-empty-placeName",
            "<placeName/>",
            False,
        ),
        (
            "invalid-empty-publicationStmt",
            "<publicationStmt/>",
            False,
        ),
        (
            "invalid-empty-publisher",
            "<publisher/>",
            False,
        ),
        (
            "invalid-empty-pubPlace",
            "<pubPlace ref='loc123456'/>",
            False,
        ),
        (
            "invalid-empty-q",
            "<q/>",
            False,
        ),
        (
            "invalid-empty-quote",
            "<quote/>",
            False,
        ),
        (
            "invalid-empty-repository",
            "<repository xml:lang='de'/>",
            False,
        ),
        (
            "invalid-empty-resp",
            "<resp/>",
            False,
        ),
        (
            "invalid-empty-row",
            "<row/>",
            False,
        ),
        (
            "invalid-empty-respStmt",
            "<resp/>",
            False,
        ),
        (
            "invalid-empty-sealDesc",
            "<sealDesc/>",
            False,
        ),
        (
            "invalid-empty-seg",
            "<seg/>",
            False,
        ),
        (
            "invalid-empty-settlement",
            "<settlement ref='loc000001' xml:lang='de'/>",
            False,
        ),
        (
            "invalid-empty-sic",
            "<sic/>",
            False,
        ),
        (
            "invalid-empty-signed",
            "<signed/>",
            False,
        ),
        (
            "invalid-empty-sourceDesc",
            "<sourceDesc/>",
            False,
        ),
        (
            "invalid-empty-subst",
            "<subst/>",
            False,
        ),
        (
            "invalid-empty-summary",
            "<summary/>",
            False,
        ),
        (
            "invalid-empty-supplied",
            "<supplied resp='CS'/>",
            False,
        ),
        (
            "invalid-empty-support",
            "<support/>",
            False,
        ),
        (
            "invalid-empty-supportDesc",
            "<supportDesc/>",
            False,
        ),
        (
            "invalid-empty-table",
            "<table/>",
            False,
        ),
        (
            "invalid-empty-TEI",
            "<TEI xml:lang='de'/>",
            False,
        ),
        (
            "invalid-empty-teiHeader",
            "<teiHeader/>",
            False,
        ),
        (
            "invalid-empty-text",
            "<text/>",
            False,
        ),
        (
            "invalid-empty-textClass",
            "<textClass/>",
            False,
        ),
        (
            "invalid-empty-time",
            "<time when-custom='08:48:00'/>",
            False,
        ),
        (
            "invalid-empty-title",
            "<title/>",
            False,
        ),
        (
            "invalid-empty-unclear",
            "<unclear/>",
            False,
        ),
        (
            "invalid-empty-witness",
            "<witness n='A' xml:id='id-ssrq-ad28656b-5c8d-459c-afb4-3e6ddf70810d'/>",
            False,
        ),
    ],
)
def test_constraint_sch_non_empty_elements(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Tests the usage of text() for multiple elements."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-node-with-normal-whitespace",
            "<p>foo bar</p>",
            True,
        ),
        (
            "invalid-node-with-text-using-nbsp-as-unicode",
            "<p>foo bar</p>",
            False,
        ),
        (
            "invalid-node-with-text-using-nbsp-as-decimal-entity",
            "<p>foo&#160;bar</p>",
            False,
        ),
        (
            "invalid-node-with-text-using-nbsp-as-hexadecimal-entity",
            "<p>foo&#xA0;bar</p>",
            False,
        ),
    ],
)
def test_uses_nbsp_in_text_node(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Tests the global constraint, which ensures that no non-breaking-space is used."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "invalid-text-with-quotation-marks",
            """<p>foo "bar"</p>""",
            False,
        ),
        (
            "invalid-text-with-guillemets",
            """<p>foo «bar»</p>""",
            False,
        ),
        (
            "invalid-text-with-chevrons",
            """<p>foo ‹bar›</p>""",
            False,
        ),
        (
            "valid-text-quotation-marks-inside-cell",
            """<cell>foo "</cell>""",
            True,
        ),
    ],
)
def test_quotation_marks_in_text_node(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """Tests the global constraint, which ensures that no quotation marks are used."""
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-milestones-inside-body",
            """<body><div><p><pb/><cb n="a"/><cb n="b"/><lb/>foo</p></div></body>""",
            True,
        ),
        (
            "invalid-milestones-inside-back",
            """<back><div><p><pb/><cb n="a"/><cb n="b"/><lb/>foo</p></div></back>""",
            False,
        ),
        (
            "invalid-milestones-inside-header",
            """<teiHeader><summary><p><pb/><cb n="a"/><lb/>foo<cb n="b"/></p></summary></teiHeader>""",
            False,
        ),
        (
            "valid-milestones-in-back",
            """<back><div><p><orig><pb/><cb n="a"/><cb n="b"/><lb/>foo</orig></p></div></back>""",
            True,
        ),
        (
            "valid-milestones-inside-header",
            """<teiHeader><summary><p><orig><pb/><cb/><lb/>foo</orig></p></summary></teiHeader>""",
            True,
        ),
    ],
)
def test_milestones(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """
    Tests the global constraint, which ensures that pb, cb and lb are not used outside body or orig.
    """
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "invalid-duplicate-xml-ids",
            """<TEI><listBibl><bibl xml:id="foo">bar</bibl><bibl xml:id="foo">bar</bibl></listBibl></TEI>""",
            False,
        ),
        (
            "valid-xml-ids",
            """<TEI><listBibl><bibl xml:id="foo">bar</bibl><bibl xml:id="baz">bar</bibl></listBibl></TEI>""",
            True,
        ),
    ],
)
def test_unique_xml_ids(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """
    Tests the global constraint, which ensures the uniqueness of xml_id attributes.
    """
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result


@pytest.mark.parametrize(
    "name, markup, result",
    [
        (
            "valid-ref-inside-app-with-two-targets",
            """
            <app>
                <note type='text_comparison'>
                    <ref target='http://example.com http://example.org'/>
                    <orig>foo</orig>
                </note>
            </app>
            """,
            True,
        ),
        (
            "invalid-ref-outside-app-with-two-targets",
            """
            <bibl>
                <ref target='http://example.com http://example.org'/>
            </bibl>
            """,
            False,
        ),
    ],
)
def test_target_with_two_values(
    main_constraints: str, writer: SimpleTEIWriter, name: str, markup: str, result: bool
):
    """
    Tests the global constraint, which ensures that multiple values in @target are permitted
    only when the parent element is tei:note with @type="text_comparison".
    """
    writer.write(name, add_tei_namespace(markup))
    reports: list[SchematronResult] = apply_schematron_validation(
        input=writer.list(), isosch=main_constraints
    )
    assert reports[0].report.is_valid() is result
