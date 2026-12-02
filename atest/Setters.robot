*** Settings ***
Documentation       Setter keywords last for the current test only.
Library             ImageCompare
Library             OperatingSystem

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${LEFT}             ${TESTDATA}/Beach_left.jpg
${RIGHT}            ${TESTDATA}/Beach_right.jpg


*** Test Cases ***
Set Threshold loosens later comparisons
    Set Threshold    0.05
    Compare Images    ${LEFT}    ${RIGHT}

Next test starts from the import values
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${LEFT}    ${RIGHT}

Per-call threshold wins over the setter
    Set Threshold    0.05
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${LEFT}    ${RIGHT}    threshold=0.0

Invalid setter values are rejected
    Run Keyword And Expect Error    *threshold*    Set Threshold    1.5
    Run Keyword And Expect Error    *screenshot_format*    Set Screenshot Format    gif

Set Take Screenshots False logs nothing for a passing comparison
    Remove Directory    ${OUTPUT DIR}${/}setters-screenshots    recursive=True
    Set Screenshot Dir    setters-screenshots
    Set Take Screenshots    True
    Set Take Screenshots    False
    Compare Images    ${LEFT}    ${LEFT}
    Directory Should Not Exist    ${OUTPUT DIR}${/}setters-screenshots

Set Embed Screenshots writes no files
    Remove Directory    ${OUTPUT DIR}${/}setters-embedded    recursive=True
    Set Screenshot Dir    setters-embedded
    Set Embed Screenshots    True
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${LEFT}    ${RIGHT}
    Directory Should Not Exist    ${OUTPUT DIR}${/}setters-embedded

Set Show Diff logs the difference image
    Remove Directory    ${OUTPUT DIR}${/}setters-diff    recursive=True
    Set Screenshot Dir    setters-diff
    Set Show Diff    True
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${LEFT}    ${RIGHT}
    ${diff}=    List Files In Directory    ${OUTPUT DIR}${/}setters-diff    *_diff.*
    Length Should Be    ${diff}    1
