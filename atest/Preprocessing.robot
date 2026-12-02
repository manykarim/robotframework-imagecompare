*** Settings ***
Documentation       resize_candidate and block_based_ssim.
Library             ImageCompare
Library             resources/PreprocessingFixtures.py

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${FIXTURES}         ${OUTPUT DIR}${/}preprocessing-fixtures


*** Test Cases ***
Downscaled screenshot passes with resize_candidate
    ${half}=    Create Downscaled Copy    ${TESTDATA}/Beach_left.jpg    ${FIXTURES}
    Run Keyword And Expect Error    The compared images have different dimensions*
    ...    Compare Images    ${TESTDATA}/Beach_left.jpg    ${half}
    Compare Images    ${TESTDATA}/Beach_left.jpg    ${half}    resize_candidate=True    threshold=0.2

Block based SSIM catches a local change
    ${page}    ${changed}=    Create Page With Local Change    ${FIXTURES}
    Compare Images    ${page}    ${changed}    threshold=0.002
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${page}    ${changed}    threshold=0.002    block_based_ssim=True
