*** Settings ***
Documentation       How reference and candidate files are read.
Library             ImageCompare
Library             OperatingSystem
Library             resources/LoadingFixtures.py

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${FIXTURES}         ${OUTPUT DIR}${/}loading-fixtures


*** Test Cases ***
Missing candidate fails with its path
    ${candidate}=    Set Variable    ${FIXTURES}${/}does_not_exist.png
    Run Keyword And Expect Error    The candidate file does not exist: ${candidate}
    ...    Compare Images    ${TESTDATA}/Beach_left.jpg    ${candidate}

Empty candidate fails as unreadable
    ${candidate}=    Set Variable    ${FIXTURES}${/}empty.png
    Create File    ${candidate}
    Run Keyword And Expect Error    No image could be read from ${candidate}.*
    ...    Compare Images    ${TESTDATA}/Beach_left.jpg    ${candidate}

Hidden colour under full transparency is ignored
    ${black}    ${red}=    Create Transparent Pair    ${FIXTURES}
    Compare Images    ${black}    ${red}
