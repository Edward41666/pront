import io.github.keiyoushi.gradle.api.ContentWarning

plugins {
    alias(kei.plugins.extension)
}

keiyoushi {
    name = "Reino Mangá"
    versionCode = 1
    contentWarning = ContentWarning.MIXED

    source {
        lang = "pt-BR"
        baseUrl = "https://reinomanga.com.br"
    }
}
