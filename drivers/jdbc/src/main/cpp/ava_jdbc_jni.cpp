/* JNI shim for the AVA JDBC driver.
 *
 * Binds to the stable C ABI (api/c/ava.h) rather than engine internals, so the
 * handles crossing into Java are exactly the opaque pointers the C ABI hands
 * out and are never reinterpreted as another type. Result pages are converted
 * to Java objects here; no engine pointer escapes into Java.
 */
#include <jni.h>
#include <ava.h>

#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

namespace {

/* AVA P_DATATYPE, from common/types.h. Kept here as plain constants so this
 * file depends only on the C ABI. */
enum {
  T_DOUBLE = 0, T_FLOAT = 1, T_INT = 2, T_UINT = 3, T_SHORT = 4, T_USHORT = 5,
  T_LONG = 6, T_ULONG = 7, T_CHAR = 8, T_VARCHAR = 9, T_DATE = 10, T_TIME = 11,
  T_BOOL = 12, T_DATETIME = 13, T_TOKEN = 14, T_VIRTUAL = 15, T_VECTYPE = 16,
  T_DATETIME2 = 17, T_DATETIME2TZ = 18
};

bool isStringType(int t) {
  return t == T_VARCHAR || t == T_CHAR || t == T_TOKEN;
}

void throwSQL(JNIEnv* env, const std::string& msg) {
  jclass c = env->FindClass("java/sql/SQLException");
  if (c)
    env->ThrowNew(c, msg.c_str());
}

/* Scoped UTF-8 view of a jstring; releases on scope exit. */
class JStr {
 public:
  JStr(JNIEnv* env, jstring s) : _env(env), _js(s), _p(0) {
    if (s)
      _p = env->GetStringUTFChars(s, 0);
  }
  ~JStr() {
    if (_p)
      _env->ReleaseStringUTFChars(_js, _p);
  }
  const char* c_str() const { return _p ? _p : ""; }
 private:
  JNIEnv* _env;
  jstring _js;
  const char* _p;
  JStr(const JStr&);
  JStr& operator=(const JStr&);
};

ava_session_t* sess(jlong h) { return (ava_session_t*)(intptr_t)h; }
ava_result_t* res(jlong h) { return (ava_result_t*)(intptr_t)h; }
ava_stmt_t* stmt(jlong h) { return (ava_stmt_t*)(intptr_t)h; }

const char* statusText(ava_status st) {
  switch (st) {
    case AVA_OK: return "ok";
    case AVA_ERR_SQL: return "SQL error";
    case AVA_ERR_NOT_FOUND: return "not found";
    case AVA_ERR_TYPE: return "type error";
    case AVA_ERR_LICENSE: return "license error";
    case AVA_ERR_CANCELLED: return "cancelled";
    case AVA_ERR_UNSUPPORTED: return "unsupported";
    case AVA_ERR_CAPACITY: return "capacity exceeded";
    case AVA_ERR_DEADLINE: return "deadline exceeded";
    case AVA_ERR_MEMORY: return "memory bound exceeded";
    case AVA_ERR_BUSY: return "server busy";
    case AVA_ERR_PRINCIPAL: return "principal refused";
    default: return "unknown error";
  }
}

int b64val(unsigned char c)
{
  if (c >= 'A' && c <= 'Z')
    return c - 'A';
  if (c >= 'a' && c <= 'z')
    return c - 'a' + 26;
  if (c >= '0' && c <= '9')
    return c - '0' + 52;
  if (c == '-')
    return 62;
  if (c == '_')
    return 63;
  return -1;
}

std::string b64url_decode(const std::string& in)
{
  std::string out;
  int val = 0;
  int valb = -8;
  for (size_t i = 0; i < in.size(); i++) {
    unsigned char c = (unsigned char)in[i];
    if (c == '=')
      break;
    int d = b64val(c);
    if (d < 0)
      return std::string();
    val = (val << 6) + d;
    valb += 6;
    if (valb >= 0) {
      out.push_back((char)((val >> valb) & 0xFF));
      valb -= 8;
    }
  }
  return out;
}

std::string jwt_subject(const std::string& token)
{
  size_t d1 = token.find('.');
  if (d1 == std::string::npos)
    return std::string();
  size_t d2 = token.find('.', d1 + 1);
  if (d2 == std::string::npos)
    return std::string();
  std::string json = b64url_decode(token.substr(d1 + 1, d2 - d1 - 1));
  std::string key = "\"sub\"";
  size_t p = json.find(key);
  if (p == std::string::npos)
    return std::string();
  p = json.find('"', p + key.size());
  if (p == std::string::npos)
    return std::string();
  size_t e = json.find('"', p + 1);
  if (e == std::string::npos)
    return std::string();
  return json.substr(p + 1, e - p - 1);
}

std::string chosen_token(const std::string& primary)
{
  if (!primary.empty())
    return primary;
  const char* env = std::getenv("AVA_PRINCIPAL_TOKEN");
  if (env && env[0])
    return std::string(env);
  return std::string();
}

/* Error text for a session, preferring the engine's own message. */
std::string sessErr(ava_session_t* s, ava_status st) {
  const char* e = s ? ava_last_error(s) : 0;
  if (e && *e)
    return std::string(e);
  return std::string(statusText(st));
}

}  // namespace

extern "C" {

JNIEXPORT jlong JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_sessionOpen(JNIEnv* env, jclass,
                                                       jstring jlicense, jstring jtoken,
                                                       jstring juser) {
  ava_status st = AVA_OK;
  ava_session_t* s = 0;
  JStr lic(env, jlicense);
  JStr tok(env, jtoken);
  JStr user(env, juser);
  std::string token = jtoken ? chosen_token(tok.c_str()) : chosen_token("");
  ava_session_opts_v2 opts;
  std::memset(&opts, 0, sizeof(opts));
  opts.struct_size = sizeof(opts);
  if (jlicense)
    opts.license_file = lic.c_str();
  opts.principal_token = token.empty() ? 0 : token.c_str();
  s = ava_session_open_v2(&opts, &st);
  if (!s) {
    throwSQL(env, std::string("ava_session_open failed: ") + statusText(st));
    return 0;
  }
  if (juser && user.c_str()[0] && jwt_subject(token) != user.c_str()) {
    ava_session_close(s);
    throwSQL(env, "user name does not match the principal");
    return 0;
  }
  return (jlong)(intptr_t)s;
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_sessionClose(JNIEnv*, jclass, jlong h) {
  if (h)
    ava_session_close(sess(h));
}

JNIEXPORT jstring JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_version(JNIEnv* env, jclass) {
  const char* v = ava_version();
  return env->NewStringUTF(v ? v : "");
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_exec(JNIEnv* env, jclass, jlong h,
                                                jstring jsql) {
  if (!h) {
    throwSQL(env, "connection is closed");
    return;
  }
  JStr sql(env, jsql);
  ava_status st = ava_exec(sess(h), sql.c_str());
  if (st != AVA_OK)
    throwSQL(env, sessErr(sess(h), st));
}

JNIEXPORT jlong JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_select(JNIEnv* env, jclass, jlong h,
                                                  jstring jsql) {
  if (!h) {
    throwSQL(env, "connection is closed");
    return 0;
  }
  JStr sql(env, jsql);
  ava_status st = AVA_OK;
  ava_result_t* r = ava_select(sess(h), sql.c_str(), &st);
  if (!r) {
    throwSQL(env, sessErr(sess(h), st));
    return 0;
  }
  return (jlong)(intptr_t)r;
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultFree(JNIEnv*, jclass, jlong h) {
  if (h)
    ava_result_free(res(h));
}

JNIEXPORT jint JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultNrows(JNIEnv*, jclass, jlong h) {
  return h ? ava_result_nrows(res(h)) : 0;
}

JNIEXPORT jint JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultNcols(JNIEnv*, jclass, jlong h) {
  return h ? ava_result_ncols(res(h)) : 0;
}

JNIEXPORT jstring JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultColName(JNIEnv* env, jclass,
                                                         jlong h, jint col) {
  if (!h)
    return env->NewStringUTF("");
  const char* n = ava_result_col_name(res(h), (int)col);
  return env->NewStringUTF(n ? n : "");
}

JNIEXPORT jstring JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultTable(JNIEnv* env, jclass, jlong h) {
  if (!h)
    return env->NewStringUTF("");
  const char* n = ava_result_table(res(h));
  return env->NewStringUTF(n ? n : "");
}

/* Column type ids for a result, as an int[] of length ncols. Taken from a
 * zero-row page so it reflects the same source as the data pages. */
JNIEXPORT jintArray JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultTypes(JNIEnv* env, jclass, jlong h) {
  if (!h)
    return 0;
  int ncols = ava_result_ncols(res(h));
  if (ncols <= 0)
    return env->NewIntArray(0);
  std::vector<ava_col_view> views((size_t)ncols);
  std::memset(&views[0], 0, sizeof(ava_col_view) * (size_t)ncols);
  ava_status st = ava_result_page(res(h), 0, 0, &views[0]);
  if (st != AVA_OK) {
    throwSQL(env, std::string("ava_result_page failed: ") + statusText(st));
    return 0;
  }
  std::vector<jint> ids((size_t)ncols);
  for (int c = 0; c < ncols; c++)
    ids[(size_t)c] = (jint)views[(size_t)c].type_id;
  jintArray out = env->NewIntArray(ncols);
  if (out)
    env->SetIntArrayRegion(out, 0, ncols, &ids[0]);
  return out;
}

/* Fetch [offset, offset+n) as an Object[] of per-column arrays:
 *   string-like -> String[]
 *   floating    -> double[]
 *   everything else (ints, bool, date, time, datetime) -> long[]
 * Java maps these to JDBC types; the raw type ids come from resultTypes.
 * DOUBLE/DATETIME share a double payload, which is why DATETIME lands in the
 * floating branch rather than the integral one. */
JNIEXPORT jobjectArray JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_resultPage(JNIEnv* env, jclass, jlong h,
                                                      jint offset, jint n) {
  if (!h) {
    throwSQL(env, "result is closed");
    return 0;
  }
  int ncols = ava_result_ncols(res(h));
  if (ncols <= 0)
    return env->NewObjectArray(0, env->FindClass("java/lang/Object"), 0);

  std::vector<ava_col_view> views((size_t)ncols);
  std::memset(&views[0], 0, sizeof(ava_col_view) * (size_t)ncols);
  ava_status st = ava_result_page(res(h), (int)offset, (int)n, &views[0]);
  if (st != AVA_OK) {
    throwSQL(env, std::string("ava_result_page failed: ") + statusText(st));
    return 0;
  }

  jclass objClass = env->FindClass("java/lang/Object");
  jclass strClass = env->FindClass("java/lang/String");
  if (!objClass || !strClass)
    return 0;
  jobjectArray out = env->NewObjectArray(ncols, objClass, 0);
  if (!out)
    return 0;

  for (int c = 0; c < ncols; c++) {
    const ava_col_view& v = views[(size_t)c];
    int rows = v.nrows;
    int t = v.type_id;

    if (isStringType(t)) {
      jobjectArray col = env->NewObjectArray(rows, strClass, 0);
      if (!col)
        return 0;
      const char* const* p = (const char* const*)v.data;
      for (int i = 0; i < rows; i++) {
        const char* s = (p && p[i]) ? p[i] : "";
        jstring js = env->NewStringUTF(s);
        env->SetObjectArrayElement(col, i, js);
        env->DeleteLocalRef(js);
      }
      env->SetObjectArrayElement(out, c, col);
      env->DeleteLocalRef(col);
      continue;
    }

    if (t == T_DOUBLE || t == T_FLOAT || t == T_DATETIME) {
      std::vector<jdouble> buf((size_t)(rows > 0 ? rows : 1), 0.0);
      for (int i = 0; i < rows; i++) {
        if (!v.data)
          break;
        if (t == T_FLOAT) {
          float f = 0.0f;
          std::memcpy(&f, (const char*)v.data + sizeof(float) * (size_t)i, sizeof(f));
          buf[(size_t)i] = (jdouble)f;
        } else {
          double d = 0.0;
          std::memcpy(&d, (const char*)v.data + sizeof(double) * (size_t)i, sizeof(d));
          buf[(size_t)i] = (jdouble)d;
        }
      }
      jdoubleArray col = env->NewDoubleArray(rows);
      if (!col)
        return 0;
      if (rows > 0)
        env->SetDoubleArrayRegion(col, 0, rows, &buf[0]);
      env->SetObjectArrayElement(out, c, col);
      env->DeleteLocalRef(col);
      continue;
    }

    /* Integral, bool, date, time and the DATETIME2 family all arrive as
     * fixed-width little-endian payloads; widen each to jlong by its own
     * element size. DATETIME2/DATETIME2TZ are int64 microseconds since the
     * Unix epoch, so they take the default 8-byte path unchanged -- unlike
     * legacy T_DATETIME, which is a double handled above. */
    size_t es = 8;
    if (t == T_SHORT || t == T_USHORT)
      es = 2;
    else if (t == T_INT || t == T_UINT || t == T_TIME)
      es = 4;
    else if (t == T_BOOL)
      es = 1;

    std::vector<jlong> buf((size_t)(rows > 0 ? rows : 1), 0);
    for (int i = 0; i < rows; i++) {
      if (!v.data)
        break;
      const char* src = (const char*)v.data + es * (size_t)i;
      long long val = 0;
      if (es == 1) {
        unsigned char b = 0;
        std::memcpy(&b, src, 1);
        val = b ? 1 : 0;
      } else if (es == 2) {
        if (t == T_USHORT) {
          unsigned short u = 0;
          std::memcpy(&u, src, 2);
          val = u;
        } else {
          short sv = 0;
          std::memcpy(&sv, src, 2);
          val = sv;
        }
      } else if (es == 4) {
        if (t == T_UINT || t == T_TIME) {
          unsigned int u = 0;
          std::memcpy(&u, src, 4);
          val = u;
        } else {
          int iv = 0;
          std::memcpy(&iv, src, 4);
          val = iv;
        }
      } else {
        long long lv = 0;
        std::memcpy(&lv, src, 8);
        val = lv;
      }
      buf[(size_t)i] = (jlong)val;
    }
    jlongArray col = env->NewLongArray(rows);
    if (!col)
      return 0;
    if (rows > 0)
      env->SetLongArrayRegion(col, 0, rows, &buf[0]);
    env->SetObjectArrayElement(out, c, col);
    env->DeleteLocalRef(col);
  }
  return out;
}

JNIEXPORT jobjectArray JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_listTables(JNIEnv* env, jclass, jlong h) {
  jclass strClass = env->FindClass("java/lang/String");
  if (!h || !strClass)
    return 0;
  char** names = 0;
  int n = 0;
  ava_status st = ava_list_tables(sess(h), &names, &n);
  if (st != AVA_OK) {
    throwSQL(env, sessErr(sess(h), st));
    return 0;
  }
  jobjectArray out = env->NewObjectArray(n, strClass, 0);
  if (out) {
    for (int i = 0; i < n; i++) {
      jstring js = env->NewStringUTF(names[i] ? names[i] : "");
      env->SetObjectArrayElement(out, i, js);
      env->DeleteLocalRef(js);
    }
  }
  ava_free_string_array(names, n);
  return out;
}

/* Column names of a table, as String[]. Types come from describeTypes. */
JNIEXPORT jobjectArray JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_describeNames(JNIEnv* env, jclass,
                                                         jlong h, jstring jtable) {
  jclass strClass = env->FindClass("java/lang/String");
  if (!h || !strClass)
    return 0;
  JStr table(env, jtable);
  char** names = 0;
  int* types = 0;
  int ncols = 0;
  ava_status st = ava_describe_table(sess(h), table.c_str(), &names, &types, &ncols);
  if (st != AVA_OK) {
    throwSQL(env, sessErr(sess(h), st));
    return 0;
  }
  jobjectArray out = env->NewObjectArray(ncols, strClass, 0);
  if (out) {
    for (int i = 0; i < ncols; i++) {
      jstring js = env->NewStringUTF(names[i] ? names[i] : "");
      env->SetObjectArrayElement(out, i, js);
      env->DeleteLocalRef(js);
    }
  }
  ava_free_string_array(names, ncols);
  ava_free_int_array(types);
  return out;
}

JNIEXPORT jintArray JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_describeTypes(JNIEnv* env, jclass,
                                                         jlong h, jstring jtable) {
  if (!h)
    return 0;
  JStr table(env, jtable);
  char** names = 0;
  int* types = 0;
  int ncols = 0;
  ava_status st = ava_describe_table(sess(h), table.c_str(), &names, &types, &ncols);
  if (st != AVA_OK) {
    throwSQL(env, sessErr(sess(h), st));
    return 0;
  }
  jintArray out = env->NewIntArray(ncols);
  if (out && ncols > 0) {
    std::vector<jint> ids((size_t)ncols);
    for (int i = 0; i < ncols; i++)
      ids[(size_t)i] = (jint)types[i];
    env->SetIntArrayRegion(out, 0, ncols, &ids[0]);
  }
  ava_free_string_array(names, ncols);
  ava_free_int_array(types);
  return out;
}

JNIEXPORT jlong JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_prepare(JNIEnv* env, jclass, jlong h,
                                                   jstring jsql) {
  if (!h) {
    throwSQL(env, "connection is closed");
    return 0;
  }
  JStr sql(env, jsql);
  ava_status st = AVA_OK;
  ava_stmt_t* p = ava_prepare(sess(h), sql.c_str(), &st);
  if (!p) {
    throwSQL(env, sessErr(sess(h), st));
    return 0;
  }
  return (jlong)(intptr_t)p;
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_stmtFree(JNIEnv*, jclass, jlong h) {
  if (h)
    ava_stmt_free(stmt(h));
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_bindNull(JNIEnv* env, jclass, jlong h,
                                                    jint idx) {
  if (!h) {
    throwSQL(env, "statement is closed");
    return;
  }
  ava_status st = ava_bind_null(stmt(h), (int)idx - 1);
  if (st != AVA_OK)
    throwSQL(env, std::string("bind failed: ") + statusText(st));
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_bindLong(JNIEnv* env, jclass, jlong h,
                                                    jint idx, jlong v) {
  if (!h) {
    throwSQL(env, "statement is closed");
    return;
  }
  ava_status st = ava_bind_i64(stmt(h), (int)idx - 1, (int64_t)v);
  if (st != AVA_OK)
    throwSQL(env, std::string("bind failed: ") + statusText(st));
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_bindDouble(JNIEnv* env, jclass, jlong h,
                                                      jint idx, jdouble v) {
  if (!h) {
    throwSQL(env, "statement is closed");
    return;
  }
  ava_status st = ava_bind_f64(stmt(h), (int)idx - 1, (double)v);
  if (st != AVA_OK)
    throwSQL(env, std::string("bind failed: ") + statusText(st));
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_bindString(JNIEnv* env, jclass, jlong h,
                                                      jint idx, jstring jv) {
  if (!h) {
    throwSQL(env, "statement is closed");
    return;
  }
  JStr v(env, jv);
  ava_status st = ava_bind_str(stmt(h), (int)idx - 1, v.c_str());
  if (st != AVA_OK)
    throwSQL(env, std::string("bind failed: ") + statusText(st));
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_execStmt(JNIEnv* env, jclass, jlong h) {
  if (!h) {
    throwSQL(env, "statement is closed");
    return;
  }
  ava_status st = ava_exec_stmt(stmt(h));
  if (st != AVA_OK)
    throwSQL(env, std::string("execute failed: ") + statusText(st));
}

JNIEXPORT jlong JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_selectStmt(JNIEnv* env, jclass, jlong h) {
  if (!h) {
    throwSQL(env, "statement is closed");
    return 0;
  }
  ava_status st = AVA_OK;
  ava_result_t* r = ava_select_stmt(stmt(h), &st);
  if (!r) {
    throwSQL(env, std::string("query failed: ") + statusText(st));
    return 0;
  }
  return (jlong)(intptr_t)r;
}

JNIEXPORT void JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_cancel(JNIEnv* env, jclass, jlong h,
                                                  jstring jqid) {
  if (!h)
    return;
  JStr qid(env, jqid);
  ava_status st = ava_cancel(sess(h), jqid ? qid.c_str() : 0);
  if (st != AVA_OK && st != AVA_ERR_NOT_FOUND)
    throwSQL(env, sessErr(sess(h), st));
}

JNIEXPORT jstring JNICALL
Java_com_avainformatics_ava_jdbc_AvaNative_lastQueryId(JNIEnv* env, jclass, jlong h) {
  if (!h)
    return env->NewStringUTF("");
  const char* q = ava_last_query_id(sess(h));
  return env->NewStringUTF(q ? q : "");
}

}  // extern "C"
