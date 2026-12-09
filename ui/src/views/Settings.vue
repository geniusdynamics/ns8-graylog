<!--
  Copyright (C) 2022 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getConfiguration">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-configuration')"
          :description="error.getConfiguration"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <cv-form @submit.prevent="configureModule">
            <NsTextInput
              :label="$t('settings.graylog_fqdn')"
              placeholder="graylog.example.org"
              v-model.trim="host"
              class="mg-bottom"
              :invalid-message="$t(error.host)"
              :disabled="loading.getConfiguration || loading.configureModule"
              ref="host"
            />
            <NsTextInput
              type="number"
              v-if="opensearchBackend === 'builtin'"
              :label="$t('settings.datanode_heap')"
              :helperText="$t('settings.datanode_heap_hint')"
              v-model.trim="heapMb"
              class="mg-bottom"
              :invalid-message="$t(error.heapMb)"
              :disabled="loading.getConfiguration || loading.configureModule"
              ref="heapMb"
            />
            <!-- search backend: the built-in Data Node or an ns8-opensearch module -->
            <cv-radio-group :vertical="true" class="mg-bottom">
              <div class="mg-bottom-sm">
                {{ $t("settings.search_backend") }}
              </div>
              <cv-radio-button
                :label="$t('settings.backend_builtin')"
                value="builtin"
                v-model="opensearchBackend"
              />
              <cv-radio-button
                :label="$t('settings.backend_external')"
                value="external"
                v-model="opensearchBackend"
              />
            </cv-radio-group>
            <NsComboBox
              v-if="opensearchBackend === 'external'"
              v-model="opensearchProvider"
              :title="$t('settings.opensearch_provider')"
              :label="$t('settings.select_opensearch')"
              :options="opensearchProviderOptions"
              :invalid-message="$t(error.opensearch_provider)"
              :disabled="stillLoading"
              class="mg-bottom"
              ref="opensearch_provider"
            />
            <NsComboBox
              v-model="userDomain"
              :title="$t('settings.user_domain')"
              :label="$t('settings.select_user_domain')"
              :options="userDomainOptions"
              :disabled="stillLoading"
              class="mg-bottom"
              ref="user_domain"
            />
            <!-- optional single sign-on through an NS8 identity provider -->
            <h4 class="mg-bottom-sm">{{ $t("settings.sso") }}</h4>
            <NsToggle
              value="ssoEnabled"
              :label="$t('settings.sso_enable')"
              v-model="sso.enabled"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template #tooltip>
                <div class="mg-bottom-sm">{{ $t("settings.sso_tooltip") }}</div>
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <template v-if="sso.enabled">
              <NsInlineNotification
                v-if="!ssoProviders.length"
                kind="warning"
                :title="$t('settings.sso_no_providers')"
                :showCloseButton="false"
                class="mg-bottom"
              />
              <NsComboBox
                v-model="sso.provider"
                :title="$t('settings.sso_provider')"
                :label="$t('settings.sso_select_provider')"
                :options="ssoProviderOptions"
                :invalid-message="$t(error.sso_provider)"
                :disabled="stillLoading"
                class="mg-bottom"
                @change="sso.domain = ''"
                ref="sso_provider"
              />
              <NsComboBox
                v-if="sso.provider"
                v-model="sso.domain"
                :title="$t('settings.sso_domain')"
                :label="$t('settings.sso_select_domain')"
                :options="ssoDomainOptions"
                :invalid-message="$t(error.sso_domain)"
                :disabled="stillLoading"
                class="mg-bottom"
                ref="sso_domain"
              />
              <p class="mg-bottom">
                {{ $t("settings.sso_callback") }}:
                <code>{{ ssoCallbackUrl }}</code>
              </p>
            </template>
            <!-- log ingestion -->
            <h4 class="mg-bottom-sm">{{ $t("settings.ingestion") }}</h4>
            <NsToggle
              value="syslog"
              :label="$t('settings.ingest_syslog')"
              v-model="ingestion.syslog"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsToggle
              value="gelf"
              :label="$t('settings.ingest_gelf')"
              v-model="ingestion.gelf"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsToggle
              value="beats"
              :label="$t('settings.ingest_beats')"
              v-model="ingestion.beats"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <p v-if="ingestionEnabled" class="mg-bottom">
              {{ $t("settings.ingestion_ports") }}:
              <span v-if="ingestion.syslog"
                >syslog {{ ports.syslog_tcp }}/tcp
                {{ ports.syslog_udp }}/udp</span
              >
              <span v-if="ingestion.gelf">
                · GELF {{ ports.gelf_tcp }}/tcp {{ ports.gelf_udp }}/udp</span
              >
              <span v-if="ingestion.beats">
                · Beats {{ ports.beats_tcp }}/tcp</span
              >
            </p>
            <NsToggle
              value="letsEncrypt"
              :label="core.$t('apps_lets_encrypt.request_https_certificate')"
              v-model="isLetsEncryptEnabled"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template #tooltip>
                <div class="mg-bottom-sm">
                  {{ core.$t("apps_lets_encrypt.lets_encrypt_tips") }}
                </div>
                <div class="mg-bottom-sm">
                  <cv-link @click="goToCertificates">
                    {{ core.$t("apps_lets_encrypt.go_to_tls_certificates") }}
                  </cv-link>
                </div>
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <cv-row
              v-if="isLetsEncryptCurrentlyEnabled && !isLetsEncryptEnabled"
            >
              <cv-column>
                <NsInlineNotification
                  kind="warning"
                  :title="
                    core.$t('apps_lets_encrypt.lets_encrypt_disabled_warning')
                  "
                  :description="
                    core.$t(
                      'apps_lets_encrypt.lets_encrypt_disabled_warning_description',
                      {
                        node: this.status.node_ui_name
                          ? this.status.node_ui_name
                          : this.status.node,
                      }
                    )
                  "
                  :showCloseButton="false"
                />
              </cv-column>
            </cv-row>
            <NsToggle
              value="httpToHttps"
              :label="$t('settings.http_to_https')"
              v-model="isHttpToHttpsEnabled"
              :disabled="loading.getConfiguration || loading.configureModule"
              class="mg-bottom"
            >
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <cv-row v-if="error.configureModule">
              <cv-column>
                <NsInlineNotification
                  kind="error"
                  :title="$t('action.configure-module')"
                  :description="error.configureModule"
                  :showCloseButton="false"
                />
              </cv-column>
            </cv-row>
            <cv-row v-if="error.getStatus">
              <cv-column>
                <NsInlineNotification
                  kind="error"
                  :title="$t('action.get-status')"
                  :description="error.getStatus"
                  :showCloseButton="false"
                />
              </cv-column>
            </cv-row>
            <cv-row v-if="validationErrorDetails.length">
              <cv-column>
                <NsInlineNotification
                  kind="error"
                  :title="
                    core.$t('apps_lets_encrypt.cannot_obtain_certificate')
                  "
                  :showCloseButton="false"
                >
                  <template #description>
                    <div class="flex flex-col gap-2">
                      <div
                        v-for="(detail, index) in validationErrorDetails"
                        :key="index"
                      >
                        {{ detail }}
                      </div>
                    </div>
                  </template>
                </NsInlineNotification>
              </cv-column>
            </cv-row>
            <NsButton
              kind="primary"
              :icon="Save20"
              :loading="loading.configureModule"
              :disabled="loading.getConfiguration || loading.configureModule"
              >{{ $t("settings.save") }}</NsButton
            >
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import {
  QueryParamService,
  UtilService,
  TaskService,
  IconService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";

export default {
  name: "Settings",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    QueryParamService,
    PageTitleService,
  ],
  pageTitle() {
    return this.$t("settings.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "settings",
      },
      status: {},
      validationErrorDetails: [],
      urlCheckInterval: null,
      host: "",
      heapMb: "1024",
      opensearchBackend: "builtin",
      opensearchProvider: "",
      opensearchProviders: [],
      userDomain: "",
      userDomains: [],
      sso: {
        enabled: false,
        provider: "",
        domain: "",
      },
      ssoProviders: [],
      ingestion: {
        syslog: false,
        gelf: false,
        beats: false,
      },
      ports: {},
      isLetsEncryptEnabled: false,
      isLetsEncryptCurrentlyEnabled: false,
      isHttpToHttpsEnabled: true,
      loading: {
        getConfiguration: false,
        configureModule: false,
        getStatus: false,
      },
      error: {
        getConfiguration: "",
        configureModule: "",
        host: "",
        heapMb: "",
        opensearch_provider: "",
        sso_provider: "",
        sso_domain: "",
        sso: "",
        lets_encrypt: "",
        http2https: "",
        getStatus: false,
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    opensearchProviderOptions() {
      return this.opensearchProviders.map((provider) => ({
        name: provider.module,
        label: `${provider.label} (${provider.module})`,
        value: provider.id,
      }));
    },
    ssoProviderOptions() {
      const options = this.ssoProviders.map((provider) => ({
        name: provider.module,
        label: `${provider.label} (${provider.module})`,
        value: provider.id,
      }));
      // A saved provider that is stopped right now stays selectable
      if (
        this.sso.provider &&
        !options.some((option) => option.value === this.sso.provider)
      ) {
        options.push({
          name: this.sso.provider,
          label: this.$t("settings.sso_provider_unavailable"),
          value: this.sso.provider,
        });
      }
      return options;
    },
    selectedSsoProvider() {
      return this.ssoProviders.find(
        (provider) => provider.id === this.sso.provider
      );
    },
    ssoDomainOptions() {
      const domains = this.selectedSsoProvider
        ? [...this.selectedSsoProvider.domains]
        : [];
      if (this.sso.domain && !domains.includes(this.sso.domain)) {
        domains.push(this.sso.domain);
      }
      return domains.map((domain) => ({
        name: domain,
        label: domain,
        value: domain,
      }));
    },
    ssoCallbackUrl() {
      return "https://" + (this.host || "<host>") + "/oauth2/callback";
    },
    ingestionEnabled() {
      return (
        this.ingestion.syslog || this.ingestion.gelf || this.ingestion.beats
      );
    },
    userDomainOptions() {
      const options = this.userDomains.map((domain) => ({
        name: domain,
        label: domain,
        value: domain,
      }));
      options.unshift({
        name: "local",
        label: this.$t("settings.local_users_only"),
        value: "",
      });
      return options;
    },
    stillLoading() {
      return (
        this.loading.getConfiguration ||
        this.loading.configureModule ||
        this.loading.getStatus
      );
    },
  },
  created() {
    this.getConfiguration();
    this.getStatus();
  },
  beforeRouteEnter(to, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(to, from, next) {
    clearInterval(this.urlCheckInterval);
    next();
  },
  methods: {
    goToCertificates() {
      this.core.$router.push("/settings/tls-certificates");
    },
    async getStatus() {
      this.loading.getStatus = true;
      this.error.getStatus = "";
      const taskAction = "get-status";
      const eventId = this.getUuid();
      // register to task error
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getStatusAborted
      );
      // register to task completion
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getStatusCompleted
      );
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.getStatus = this.getErrorMessage(err);
        this.loading.getStatus = false;
        return;
      }
    },
    getStatusAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getStatus = this.$t("error.generic_error");
      this.loading.getStatus = false;
    },
    getStatusCompleted(taskContext, taskResult) {
      this.status = taskResult.output;
      this.loading.getStatus = false;
    },
    async getConfiguration() {
      this.loading.getConfiguration = true;
      this.error.getConfiguration = "";
      const taskAction = "get-configuration";
      const eventId = this.getUuid();

      // register to task error
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getConfigurationAborted
      );

      // register to task completion
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getConfigurationCompleted
      );

      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];

      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.getConfiguration = this.getErrorMessage(err);
        this.loading.getConfiguration = false;
        return;
      }
    },
    getConfigurationAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getConfiguration = this.$t("error.generic_error");
      this.loading.getConfiguration = false;
    },
    getConfigurationCompleted(taskContext, taskResult) {
      const config = taskResult.output;
      this.host = config.host;
      this.heapMb = String(config.datanode_heap_mb);
      this.opensearchBackend = config.opensearch_backend;
      this.opensearchProviders = config.opensearch_providers || [];
      this.userDomains = config.user_domains || [];
      this.userDomain = config.user_domain;
      this.sso.enabled = config.sso ? config.sso.enabled : false;
      this.sso.provider = config.sso ? config.sso.provider : "";
      this.sso.domain = config.sso ? config.sso.domain : "";
      this.ssoProviders = config.sso_providers || [];
      this.ingestion = config.ingestion || {
        syslog: false,
        gelf: false,
        beats: false,
      };
      this.ports = config.ingestion_ports || {};
      this.isLetsEncryptEnabled = config.lets_encrypt;
      this.isLetsEncryptCurrentlyEnabled = config.lets_encrypt;
      this.isHttpToHttpsEnabled = config.http2https;

      this.loading.getConfiguration = false;
      this.focusElement("host");
    },
    validateConfigureModule() {
      this.clearErrors(this);
      this.validationErrorDetails = [];

      let isValidationOk = true;
      if (!this.host) {
        this.error.host = "common.required";

        if (isValidationOk) {
          this.focusElement("host");
        }
        isValidationOk = false;
      }
      if (this.opensearchBackend === "external" && !this.opensearchProvider) {
        this.error.opensearch_provider = "common.required";
        isValidationOk = false;
      }
      if (this.sso.enabled) {
        if (!this.sso.provider) {
          this.error.sso_provider = "common.required";
          isValidationOk = false;
        }
        if (!this.sso.domain) {
          this.error.sso_domain = "common.required";
          isValidationOk = false;
        }
        if (!this.isHttpToHttpsEnabled) {
          this.error.sso = "settings.sso_https_required";
          isValidationOk = false;
        }
      }
      const heap = parseInt(this.heapMb, 10);
      if (
        this.opensearchBackend === "builtin" &&
        (isNaN(heap) || heap < 512 || heap > 8192)
      ) {
        this.error.heapMb = "settings.heap_range";
        isValidationOk = false;
      }
      return isValidationOk;
    },
    configureModuleValidationFailed(validationErrors) {
      this.loading.configureModule = false;
      let focusAlreadySet = false;
      for (const validationError of validationErrors) {
        const param = validationError.parameter;
        if (validationError.details) {
          // show inline error notification with details
          this.validationErrorDetails = validationError.details
            .split("\n")
            .filter((detail) => detail.trim() !== "");
        } else {
          // set i18n error message
          this.error[param] = this.$t("settings." + validationError.error);
          if (!focusAlreadySet) {
            this.focusElement(param);
            focusAlreadySet = true;
          }
        }
      }
    },
    async configureModule() {
      this.error.test_imap = false;
      this.error.test_smtp = false;
      const isValidationOk = this.validateConfigureModule();
      if (!isValidationOk) {
        return;
      }

      this.loading.configureModule = true;
      const taskAction = "configure-module";
      const eventId = this.getUuid();

      // register to task error
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.configureModuleAborted
      );

      // register to task validation
      this.core.$root.$once(
        `${taskAction}-validation-failed-${eventId}`,
        this.configureModuleValidationFailed
      );

      // register to task completion
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.configureModuleCompleted
      );
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            host: this.host,
            datanode_heap_mb: parseInt(this.heapMb, 10),
            opensearch_backend: this.opensearchBackend,
            opensearch_provider:
              this.opensearchBackend === "external"
                ? this.opensearchProvider
                : "",
            user_domain: this.userDomain,
            ingestion: this.ingestion,
            sso: this.sso,
            lets_encrypt: this.isLetsEncryptEnabled,
            http2https: this.isHttpToHttpsEnabled,
          },
          extra: {
            title: this.$t("settings.instance_configuration", {
              instance: this.instanceName,
            }),
            description: this.$t("settings.configuring"),
            eventId,
          },
        })
      );
      const err = res[0];

      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.configureModule = this.getErrorMessage(err);
        this.loading.configureModule = false;
        return;
      }
    },
    configureModuleAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.configureModule = this.$t("error.generic_error");
      this.loading.configureModule = false;
    },
    configureModuleCompleted() {
      this.loading.configureModule = false;

      // reload configuration
      this.getConfiguration();
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
.mg-bottom {
  margin-bottom: $spacing-06;
}

.maxwidth {
  max-width: 38rem;
}
</style>
