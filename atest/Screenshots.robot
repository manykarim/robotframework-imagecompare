*** Settings ***
Documentation       Embedded screenshots and the screenshot directory.
Library             ImageCompare    embed_screenshots=True    AS    Embedded
Library             ImageCompare    screenshot_dir=img/compare    AS    Folder
Library             ImageCompare    embed_screenshots=False    AS    Default
Library             OperatingSystem

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata


*** Test Cases ***
String false keeps embedding off
    ${lib}=    Get Library Instance    Default
    Should Be Equal    ${lib.embed_screenshots}    ${False}

Failing comparison with embedded screenshots
    Remove Directory    ${OUTPUT DIR}${/}embedded-never-written    recursive=True
    Embedded.Set Screenshot Dir    embedded-never-written
    Run Keyword And Expect Error    The compared images are different.
    ...    Embedded.Compare Images    ${TESTDATA}/Beach_left.jpg    ${TESTDATA}/Beach_right.jpg
    Directory Should Not Exist    ${OUTPUT DIR}${/}embedded-never-written

Failing comparison with a screenshot directory
    Remove Directory    ${OUTPUT DIR}${/}img    recursive=True
    Run Keyword And Expect Error    The compared images are different.
    ...    Folder.Compare Images    ${TESTDATA}/Beach_left.jpg    ${TESTDATA}/Beach_right.jpg
    ${files}=    List Files In Directory    ${OUTPUT DIR}${/}img${/}compare
    Should Not Be Empty    ${files}
