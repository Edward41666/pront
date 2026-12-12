import io.github.keiyoushi.gradle.api.ContentWarning

plugins {
    alias(kei.plugins.extension)
}

keiyoushi {
    name = "GoMangas"
    versionCode = 1
    contentWarning = ContentWarning.SAFE

    source {
        lang = "pt-BR"
        baseUrl = "https://gomangas.com"
    }
}
