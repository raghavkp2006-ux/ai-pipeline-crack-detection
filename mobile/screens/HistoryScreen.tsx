import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, FlatList, Image, TouchableOpacity, Alert } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useFocusEffect } from '@react-navigation/native';
import { HistoryItem } from '../types';
import { CONFIG } from '../config';

export default function HistoryScreen() {
  const [history, setHistory] = useState<HistoryItem[]>([]);

  useFocusEffect(
    useCallback(() => {
      loadHistory();
    }, [])
  );

  const loadHistory = async () => {
    try {
      const data = await AsyncStorage.getItem('history');
      if (data) {
        setHistory(JSON.parse(data));
      } else {
        setHistory([]);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const clearHistory = async () => {
    Alert.alert("Clear History", "Are you sure you want to delete all past analyses?", [
      { text: "Cancel", style: "cancel" },
      { 
        text: "Clear", 
        style: "destructive",
        onPress: async () => {
          await AsyncStorage.removeItem('history');
          setHistory([]);
        }
      }
    ]);
  };

  const renderItem = ({ item }: { item: HistoryItem }) => {
    const hasCracks = item.defects.length > 0;
    const color = hasCracks ? CONFIG.theme.colors.accentRed : CONFIG.theme.colors.accentGreen;

    return (
      <View style={styles.card}>
        <Image source={{ uri: item.imageUri }} style={styles.thumbnail} />
        <View style={styles.cardContent}>
          <Text style={[styles.statusText, { color }]}>
            {hasCracks ? `Cracks Found (${item.defects.length})` : 'No Cracks'}
          </Text>
          <Text style={styles.dateText}>{new Date(item.timestamp).toLocaleString()}</Text>
        </View>
      </View>
    );
  };

  return (
    <View style={styles.container}>
      <View style={styles.headerRow}>
        <Text style={styles.title}>History</Text>
        <TouchableOpacity onPress={clearHistory}>
          <Text style={styles.clearText}>Clear</Text>
        </TouchableOpacity>
      </View>

      {history.length === 0 ? (
        <View style={styles.emptyContainer}>
          <Text style={styles.emptyText}>No analysis history yet.</Text>
        </View>
      ) : (
        <FlatList
          data={history}
          keyExtractor={(item) => item.id}
          renderItem={renderItem}
          contentContainerStyle={styles.list}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: CONFIG.theme.colors.background,
  },
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    paddingTop: 60,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: CONFIG.theme.colors.text,
  },
  clearText: {
    color: CONFIG.theme.colors.accentRed,
    fontSize: 16,
    fontWeight: 'bold',
  },
  list: {
    paddingHorizontal: 20,
    paddingBottom: 20,
  },
  card: {
    flexDirection: 'row',
    backgroundColor: CONFIG.theme.colors.surface,
    borderRadius: 12,
    padding: 10,
    marginBottom: 15,
    borderWidth: 1,
    borderColor: CONFIG.theme.colors.border,
    alignItems: 'center',
  },
  thumbnail: {
    width: 60,
    height: 60,
    borderRadius: 8,
    backgroundColor: CONFIG.theme.colors.surfaceHover,
  },
  cardContent: {
    marginLeft: 15,
    flex: 1,
  },
  statusText: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 5,
  },
  dateText: {
    color: CONFIG.theme.colors.textMuted,
    fontSize: 14,
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyText: {
    color: CONFIG.theme.colors.textMuted,
    fontSize: 16,
  },
});
