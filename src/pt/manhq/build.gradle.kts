import io.github.keiyoushi.gradle.api.ContentWarning

plugins {
    alias(kei.plugins.extension)
}

keiyoushi {
    name = "ManHQ"
    versionCode = 1
    contentWarning = ContentWarning.SAFE

    source {
        lang = "pt-BR"
        baseUrl = "https://manhq.com.br"
    }
}
