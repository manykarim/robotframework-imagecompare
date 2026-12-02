*** Settings ***
Documentation       Masks: input forms, validation, margin.
Library             ImageCompare
Library             Collections
Library             OperatingSystem
Library             resources/MaskFixtures.py

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${FIXTURES}         ${OUTPUT DIR}${/}mask-fixtures
${LEFT}             ${TESTDATA}/Beach_left.png
${DATE}             ${TESTDATA}/Beach_date.png
# 40x40 px at (50, 50); with the 5 px margin it covers 45..95.
${MARGIN MASK}      {"type": "coordinates", "x": 50, "y": 50, "width": 40, "height": 40}


*** Test Cases ***
Mask with page as string like the README
    Compare Images    ${LEFT}    ${DATE}
    ...    mask=[{"page": "1", "type": "area", "location": "top", "percent": 10}, {"page": "all", "type": "area", "location": "bottom", "percent": 10}]

Mask as Robot dictionaries
    ${top}=    Create Dictionary    page=all    type=area    location=top    percent=10
    ${bottom}=    Create Dictionary    page=1    type=area    location=bottom    percent=10
    ${masks}=    Create List    ${top}    ${bottom}
    Compare Images    ${LEFT}    ${DATE}    mask=${masks}

Mask shorthand
    Compare Images    ${LEFT}    ${DATE}    mask=top:10;bottom:10

Placeholder file and mask are combined
    ${file}=    Set Variable    ${FIXTURES}${/}top.json
    Create File    ${file}    {"type": "area", "location": "top", "percent": 10}
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${LEFT}    ${DATE}    placeholder_file=${file}
    Compare Images    ${LEFT}    ${DATE}    placeholder_file=${file}    mask=bottom:10

Missing placeholder file is a clear error
    Run Keyword And Expect Error    *Placeholder file does not exist*
    ...    Compare Images    ${LEFT}    ${LEFT}    placeholder_file=/nonexistent.json

Unknown mask type is a clear error
    Run Keyword And Expect Error    *Unsupported mask type 'areaa'*
    ...    Compare Images    ${LEFT}    ${DATE}    mask={"type": "areaa", "location": "top", "percent": 10}

Difference inside a mask is ignored
    ${reference}    ${inside}    ${outside}    ${band}=    Create Margin Fixtures    ${FIXTURES}
    Compare Images    ${reference}    ${inside}    mask=${MARGIN MASK}

Difference 6 px outside a mask is detected
    ${reference}    ${inside}    ${outside}    ${band}=    Create Margin Fixtures    ${FIXTURES}
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${reference}    ${outside}    mask=${MARGIN MASK}

Difference in the 5 px margin is ignored
    ${reference}    ${inside}    ${outside}    ${band}=    Create Margin Fixtures    ${FIXTURES}
    Compare Images    ${reference}    ${band}    mask=${MARGIN MASK}

Invalid mask fails before a reference run saves anything
    ${reference}=    Set Variable    ${FIXTURES}${/}never_created.png
    Remove File    ${reference}
    Set Test Variable    ${REFERENCE_RUN}    True
    Run Keyword And Expect Error    *Unsupported mask type*
    ...    Compare Images    ${reference}    ${LEFT}    mask={"type": "areaa"}
    File Should Not Exist    ${reference}

README example
    [Documentation]    The mask example from the README, applied to the beach photo.
    ${masks}=    Catenate
    ...    [
    ...    {"page": "1", "name": "Top Border", "type": "area", "location": "top", "percent": 5},
    ...    {"page": "1", "name": "Left Border", "type": "area", "location": "left", "percent": 5},
    ...    {"page": 1, "name": "Top Rectangle", "type": "coordinates", "x": 0, "y": 0, "height": 10, "width": 210, "unit": "mm"}
    ...    ]
    Compare Images    ${LEFT}    ${LEFT}    mask=${masks}
