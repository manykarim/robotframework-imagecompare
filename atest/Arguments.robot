*** Settings ***
Documentation       Typed library import and keyword arguments.
Library             ImageCompare    AS    Default
Library             ImageCompare    show_diff=False    take_screenshots=False    threshold=0.05    AS    Configured

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata


*** Test Cases ***
String false import booleans stay false
    ${lib}=    Get Library Instance    Configured
    Should Be Equal    ${lib.show_diff}    ${False}
    Should Be Equal    ${lib.take_screenshots}    ${False}

String threshold from import is used
    Configured.Compare Images    ${TESTDATA}/Beach_left.jpg    ${TESTDATA}/Beach_right.jpg

Out-of-range import threshold is rejected
    Run Keyword And Expect Error    *threshold*0.0 and 1.0*
    ...    Import Library    ImageCompare    threshold=1.5

Per-call threshold applies to one call only
    Default.Compare Images    ${TESTDATA}/Beach_left.jpg    ${TESTDATA}/Beach_right.jpg    threshold=0.05
    Run Keyword And Expect Error    The compared images are different.
    ...    Default.Compare Images    ${TESTDATA}/Beach_left.jpg    ${TESTDATA}/Beach_right.jpg

Invalid per-call threshold is rejected before comparing
    [Documentation]    The files don't exist: the threshold error comes first, so nothing is loaded or compared.
    Run Keyword And Expect Error    *threshold*
    ...    Default.Compare Images    missing_reference.png    missing_candidate.png    threshold=-0.1
    Run Keyword And Expect Error    *threshold*
    ...    Default.Compare Images    missing_reference.png    missing_candidate.png    threshold=abc

Misspelled keyword argument warns and still compares
    [Documentation]    Logs the warning "Compare Images: unknown argument 'placeholderfile' is ignored."
    Default.Compare Images    ${TESTDATA}/Beach_left.jpg    ${TESTDATA}/Beach_left.jpg    placeholderfile=masks.json
