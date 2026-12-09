*** Settings ***
Library    SSHLibrary

*** Variables ***
# Any resolvable-looking name: the schema demands a dot, nothing resolves it.
${TEST_HOST}    graylog.ns8-ci.test

*** Test Cases ***
Check if graylog is installed correctly
    ${output}  ${rc} =    Execute Command    add-module ${IMAGE_URL} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    &{output} =    Evaluate    ${output}
    Set Suite Variable    ${module_id}    ${output.module_id}

Check if graylog can be configured
    ${rc} =    Execute Command
    ...    api-cli run module/${module_id}/configure-module --data '{"host":"${TEST_HOST}","http2https":false,"lets_encrypt":false,"datanode_heap_mb":1024}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Check if graylog configuration reads back
    ${output}  ${rc} =    Execute Command    api-cli run module/${module_id}/get-configuration --data '{}'
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    ${config} =    Evaluate    json.loads('''${output}''')    modules=json
    Should Be Equal    ${config}[host]    ${TEST_HOST}
    Should Be Equal As Integers    ${config}[datanode_heap_mb]  1024

Check if graylog works as expected
    # The Graylog web interface answers. It is the Data Node preflight until the
    # setup is finished, and that needs vm.max_map_count >= 262144 on the node,
    # which CI's VM does not have: any HTTP answer is enough here.
    ${output}  ${rc} =    Execute Command    bash -c 'for i in $(seq 1 120); do code=$(curl -k -s -o /dev/null -w "%{http_code}" --resolve ${TEST_HOST}:443:127.0.0.1 https://${TEST_HOST}/); case "$code" in 000) ;; *) echo "$code"; exit 0 ;; esac; sleep 5; done; exit 1'
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    Should Match Regexp    ${output}    ^(200|401)$
Check if graylog is removed correctly
    ${rc} =    Execute Command    remove-module --no-preserve ${module_id}
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
