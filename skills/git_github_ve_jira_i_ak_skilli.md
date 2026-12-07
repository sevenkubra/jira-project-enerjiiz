# Skill: Git, GitHub ve Jira Çalışma Kuralları

**Sorumlu:** Tüm Ekip (Kübra, Yağmur, Ilgın, Kardelen)

## 1. Temel Kurallar
* `main` dalına doğrudan `git push` yapmak yasaktır.
* Her yeni göreve başlamadan önce mutlaka güncel kod çekilir:
  ```bash
  git checkout main && git pull origin main
  ```

## 2. Branch (Dal) İsimlendirme
Her Jira görevi için görev koduyla yeni dal açılır:
* **Yeni özellik:** `feat/EIZ-<numara>-kisa-aciklama` (ör. `feat/EIZ-6-seed-excel`)
* **Hata düzeltme:** `fix/EIZ-<numara>-kisa-aciklama`
* **Dokümantasyon:** `docs/EIZ-<numara>-kisa-aciklama`

## 3. Commit Mesajı Formatı
Her commit mesajı mutlaka Jira görev koduyla başlar:
* **Doğru:** `EIZ-6: 12 aylik sentetik fatura verisi eklendi`
* **Yanlış:** `degisiklikler`, `guncelleme`, `son hal`

## 4. Pull Request (PR) ve Jira Kart Akışı
1. Göreve başlayan kişi Jira kartını `To Do` $\rightarrow$ `In Progress` sütununa çeker.
2. Kod bitince `main` dalına Pull Request açılır, açıklamada değişen dosyalar kısaca yazılır ve Jira kartı `In Review` sütununa taşınır (PR linki karta yorum olarak eklenir).
3. Tech Lead (**Kübra**) kodu inceleyip `main` dalına birleştirir (Merge) ve Jira kartını `Done` yapar.
4. Testlerde hata bulunduğunda (**Ilgın**) Jira'da `Bug` tipinde kayıt açılır.
5. Sprint 1 sonunda `v0.1.0`, final teslimde `v1.0.0` GitHub Release etiketi oluşturulur.