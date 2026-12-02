*** Settings ***
Documentation       Reference runs create or replace references only when needed.
Library             ImageCompare    AS    Default
Library             ImageCompare    reference_run=False    AS    NeverPromote
Library             OperatingSystem
Library             resources/LoadingFixtures.py
Test Setup          Prepare Reference

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${WORK}             ${OUTPUT DIR}${/}reference-run
${REFERENCE}        ${WORK}${/}reference.jpg


*** Test Cases ***
Reference run creates a missing reference in a new directory
    Remove Directory    ${WORK}${/}new_dir_x    recursive=True
    Set Test Variable    ${REFERENCE_RUN}    True
    Default.Compare Images    ${WORK}${/}new_dir_x${/}ref_missing.png    ${TESTDATA}/Beach_left.png
    ${created}=    Get Binary File    ${WORK}${/}new_dir_x${/}ref_missing.png
    ${candidate}=    Get Binary File    ${TESTDATA}/Beach_left.png
    Should Be True    $created == $candidate

Missing reference fails without a reference run
    Run Keyword And Expect Error    The reference file does not exist: *REFERENCE_RUN*
    ...    Default.Compare Images    ${WORK}${/}missing.png    ${TESTDATA}/Beach_left.png
    File Should Not Exist    ${WORK}${/}missing.png

String False reference run does not overwrite
    Set Test Variable    ${REFERENCE_RUN}    False
    Run Keyword And Expect Error    The compared images are different.
    ...    Default.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_right.jpg
    Reference Should Be    ${TESTDATA}/Beach_left.jpg

Differing candidate replaces the reference
    Set Test Variable    ${REFERENCE_RUN}    True
    Default.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_right.jpg
    Reference Should Be    ${TESTDATA}/Beach_right.jpg

Identical candidate leaves the reference untouched
    Set Test Variable    ${REFERENCE_RUN}    True
    Set Modified Time    ${REFERENCE}    2001-01-01 00:00:00
    Default.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_left.jpg
    ${mtime}=    Get Modified Time    ${REFERENCE}
    Should Be Equal    ${mtime}    2001-01-01 00:00:00

Difference within threshold does not promote
    Set Test Variable    ${REFERENCE_RUN}    True
    Set Modified Time    ${REFERENCE}    2001-01-01 00:00:00
    Default.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_right.jpg    threshold=0.05
    ${mtime}=    Get Modified Time    ${REFERENCE}
    Should Be Equal    ${mtime}    2001-01-01 00:00:00

Set Reference Run switches it on without the variable
    Default.Set Reference Run    True
    Default.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_right.jpg
    Reference Should Be    ${TESTDATA}/Beach_right.jpg

Import argument wins over the variable
    Set Test Variable    ${REFERENCE_RUN}    True
    Run Keyword And Expect Error    The compared images are different.
    ...    NeverPromote.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_right.jpg
    Reference Should Be    ${TESTDATA}/Beach_left.jpg

Different dimensions fail with the plain message outside a reference run
    ${small}    ${unused}=    Create Transparent Pair    ${WORK}
    Run Keyword And Expect Error    The compared images have different dimensions:*
    ...    Default.Compare Images    ${REFERENCE}    ${small}
    Reference Should Be    ${TESTDATA}/Beach_left.jpg

Missing candidate never promotes
    Set Test Variable    ${REFERENCE_RUN}    True
    Run Keyword And Expect Error    The candidate file does not exist: *
    ...    Default.Compare Images    ${REFERENCE}    ${WORK}${/}missing_candidate.png
    Reference Should Be    ${TESTDATA}/Beach_left.jpg

Invalid mask never promotes
    Set Test Variable    ${REFERENCE_RUN}    True
    Run Keyword And Expect Error    *Unsupported mask type*
    ...    Default.Compare Images    ${REFERENCE}    ${TESTDATA}/Beach_right.jpg    mask={"type": "areaa"}
    Reference Should Be    ${TESTDATA}/Beach_left.jpg


*** Keywords ***
Prepare Reference
    Create Directory    ${WORK}
    Copy File    ${TESTDATA}/Beach_left.jpg    ${REFERENCE}

Reference Should Be
    [Arguments]    ${expected}
    ${actual}=    Get Binary File    ${REFERENCE}
    ${wanted}=    Get Binary File    ${expected}
    Should Be True    $actual == $wanted    msg=${REFERENCE} does not have the content of ${expected}
